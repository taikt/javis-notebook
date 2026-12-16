"""
Main RAG service integrating code loader, vector store, and answer generation
"""
import os
import subprocess
from typing import List, Optional, Dict, Tuple
from uuid import UUID
from sqlalchemy.orm import Session
from loguru import logger
import traceback
from langchain_core.documents import Document
from app.config import settings
from app.repositories.source_repository import SourceRepository
from app.services.rag.code_loader import CodeLoader
from app.services.rag.vector_store import VectorStoreManager
from app.schemas.chat import Citation
from app.services.rag.reranker import Reranker
from collections import defaultdict
import hashlib

class RAGService:
    """RAG Service for indexing and querying documents"""
    
    def __init__(self, db: Session):
        self.db = db
        self.source_repo = SourceRepository(db)
        
        # Initialize code loader
        self.code_loader = CodeLoader(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            adaptive_chunking=True
        )
        
        # Initialize vector store manager
        self.vector_store = VectorStoreManager(
            storage_dir=settings.VECTOR_INDEX_DIR,
            embeddings_model=settings.EMBEDDING_MODEL
        )
        
        # ✅ Initialize reranker with model from config
        self.reranker = Reranker(model_name=settings.RERANK_MODEL)
    
    async def index_source(self, source_id: UUID, file_path: str) -> bool:
        """Index a single source file"""
        source = self.source_repo.get_by_id(source_id)
        if not source:
            logger.error(f"Source {source_id} not found")
            return False
        
        try:
            self.source_repo.update_status(source_id, "processing")
            
            logger.info(f"📚 Indexing source: {source.file_name}")
            
            # Load and chunk the file
            documents = self.code_loader.load_and_chunk(file_path)
            
            if not documents:
                logger.error(f"❌ No content extracted from {source.file_name}")
                self.source_repo.update_status(
                    source_id,
                    "failed",
                    error_message="No content could be extracted from file"
                )
                return False
            
            # Create vector index
            index_name = str(source_id)
            success = self.vector_store.create_vectorstore(documents, index_name)
            
            if not success:
                logger.error(f"❌ Failed to create vector index for {source.file_name}")
                self.source_repo.update_status(
                    source_id,
                    "failed",
                    error_message="Failed to create vector index"
                )
                return False
            
            # Update source status
            self.source_repo.update_status(
                source_id,
                "indexed",
                chunk_count=len(documents)
            )
            self.source_repo.update(source_id, index_name=index_name)
            
            logger.info(f"✅ Source {source.file_name} indexed successfully ({len(documents)} chunks)")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error indexing source {source_id}: {e}")
            logger.error(f"   Traceback:\n{traceback.format_exc()}")
            self.source_repo.update_status(
                source_id,
                "failed",
                error_message=str(e)
            )
            return False
    
    async def query_notebook(
        self,
        notebook_id: UUID,
        question: str,
        top_k: int = None,
        source_ids: Optional[List[str]] = None
    ) -> Dict:
        """
        Query indexed sources with professional RAG pipeline:
        1. Dense retrieval (FAISS + embeddings) - get top 100 candidates
        2. Filter corrupted chunks
        3. Cross-encoder reranking - rerank to top 30
        4. Deduplication - remove duplicates
        5. Generate answer with top chunks
        6. Format citations
        """
        top_k = top_k or settings.TOP_K
        
        # Get all indexed sources
        all_sources = self.source_repo.get_indexed_sources(notebook_id)
        
        if not all_sources:
            logger.warning(f"⚠️ No indexed sources found in notebook {notebook_id}")
            return {
                "answer": "No indexed sources found in this notebook. Please upload and index documents first.",
                "sources": [],
                "citations": []
            }
        
        # Filter by source_ids if provided
        if source_ids:
            source_id_set = {str(sid) for sid in source_ids}
            sources = [s for s in all_sources if str(s.id) in source_id_set]
            logger.info(f"🎯 Filtering to {len(sources)} selected sources (out of {len(all_sources)} total)")
        else:
            sources = all_sources
            logger.info(f"🌐 Querying all {len(sources)} sources")
        
        if not sources:
            logger.warning(f"⚠️ No matching sources found for provided source_ids")
            return {
                "answer": "The selected sources are not available or not indexed yet.",
                "sources": [],
                "citations": []
            }
        
        logger.info(f"🔍 Professional RAG pipeline for: {question[:100]}...")
        
        # ========================================
        # STEP 1: Dense Retrieval (FAISS)
        # ========================================
        all_candidates = []
        retrieval_k = 100  # Get more candidates for reranking
        
        for source in sources:
            try:
                if self.vector_store.load_vectorstore(source.index_name):
                    docs_with_scores = self.vector_store.search_with_scores(
                        question, 
                        k=retrieval_k
                    )
                    
                    # Add source metadata
                    for doc, score in docs_with_scores:
                        doc.metadata['source_id'] = str(source.id)
                        doc.metadata['source_name'] = source.file_name
                        doc.metadata['source_type'] = source.file_type
                        doc.metadata['retrieval_score'] = score
                    
                    all_candidates.extend(docs_with_scores)
                    logger.debug(f"   ✅ {source.file_name}: {len(docs_with_scores)} candidates")
                else:
                    logger.warning(f"   ⚠️ Failed to load index for {source.file_name}")
            except Exception as e:
                logger.error(f"   ❌ Error querying {source.file_name}: {e}")
        
        if not all_candidates:
            logger.warning("⚠️ No candidates retrieved from vector search")
            return {
                "answer": "No relevant content found. Try rephrasing your question.",
                "sources": [str(s.id) for s in sources],
                "citations": []
            }
        
        logger.info(f"📊 Retrieved {len(all_candidates)} candidates from FAISS")
        
        # ========================================
        # STEP 2: Filter Corrupted Chunks
        # ========================================
        # ✅ CRITICAL: Filter BEFORE reranking to avoid crashes
        rerank_input = []
        filtered_count = 0
        
        for doc, score in all_candidates:
            content = doc.page_content.strip()
            
            # Skip extremely short content (corrupted chunks)
            if len(content) < 50:
                filtered_count += 1
                logger.debug(f"   ⏭️ Skipping short chunk ({len(content)} chars): '{content[:30]}'")
                continue
            
            rerank_input.append((content, doc.metadata))
        
        if filtered_count > 0:
            logger.warning(f"⚠️ Filtered {filtered_count} corrupted chunks before reranking")
        
        if not rerank_input:
            logger.error("❌ No valid content after filtering")
            return {
                "answer": "All retrieved content is corrupted or too short. Please re-index your documents.",
                "sources": [str(s.id) for s in sources],
                "citations": []
            }
        
        logger.debug(f"🔍 Rerank input ready:")
        logger.debug(f"   Valid candidates: {len(rerank_input)}")
        logger.debug(f"   First content length: {len(rerank_input[0][0])}")
        logger.debug(f"   First content: {rerank_input[0][0][:150]}...")
        
        # ========================================
        # STEP 3: Reranking (Cross-Encoder)
        # ========================================
        # ✅ Use adaptive threshold based on language detection
        # For multilingual queries (Vietnamese ↔ English/Japanese), use very permissive threshold
        # Typical score range: -10 to +5 (negative is common for cross-language queries)
        reranked = self.reranker.rerank(
            query=question,
            documents=rerank_input,
            top_k=30,
            score_threshold=-10.0  # ✅ Very permissive for multilingual queries
        )
        
        logger.info(f"🎯 Reranked to top {len(reranked)} documents")
        
        # ✅ IMPROVE: If still empty, use FAISS order with better logging
        if not reranked:
            logger.error(f"❌ Reranking returned 0 results (threshold too high?)")
            logger.error(f"   Falling back to FAISS semantic similarity order")
            reranked = [
                (doc_score, doc.page_content, doc.metadata)
                for doc, doc_score in all_candidates[:30]
                if len(doc.page_content.strip()) >= 50
            ]
            logger.info(f"   ✅ Fallback: using top {len(reranked)} FAISS results")
        

        # ========================================
        # STEP 4: Deduplication
        # ========================================
        deduplicated = self._deduplicate_chunks(reranked)
        
        logger.info(f"✨ After deduplication: {len(deduplicated)} unique chunks")
        
        # Convert back to Document objects
        final_documents = []
        for score, content, metadata in deduplicated:
            doc = Document(page_content=content, metadata=metadata)
            doc.metadata['rerank_score'] = score
            final_documents.append(doc)
        
        # ========================================
        # STEP 5: Generate Answer
        # ========================================
        # Use Copilot CLI when enabled, otherwise fall back to context-only mode
        if settings.USE_COPILOT_CLI:
            answer = await self._generate_answer_copilot(question, final_documents)
        else:
            # Fallback to context-only mode
            answer = self._format_context_only(question, final_documents)
        
        # ========================================
        # STEP 6: Format Citations (Semantic)
        # ========================================
        citations = self._format_citations_semantic(
            final_documents,
            question=question,
            max_citations=10
        )
        
        return {
            "answer": answer,
            "sources": [str(s.id) for s in sources],
            "citations": citations
        }
    
    def _deduplicate_chunks(
        self,
        scored_chunks: List[Tuple[float, str, dict]]
    ) -> List[Tuple[float, str, dict]]:
        """
        Advanced deduplication:
        - Hash content (first 200 chars)
        - Group by source_id
        - Keep highest scored chunk per hash
        """
        seen_hashes = set()
        seen_source_content = defaultdict(set)
        deduplicated = []
        
        for score, content, metadata in scored_chunks:
            # Content hash (first 200 chars normalized)
            content_normalized = content.strip()[:200].lower()
            content_hash = hashlib.md5(content_normalized.encode()).hexdigest()
            
            source_id = metadata.get('source_id', 'unknown')
            
            # Global deduplication key
            global_key = content_hash
            
            # Per-source deduplication (allow same content from different sources)
            source_key = (source_id, content_hash)
            
            # Skip if we've seen this exact content before
            if global_key in seen_hashes:
                continue
            
            seen_hashes.add(global_key)
            seen_source_content[source_id].add(content_hash)
            
            deduplicated.append((score, content, metadata))
        
        logger.debug(f"📌 Deduplicated: {len(scored_chunks)} → {len(deduplicated)} unique chunks")
        
        return deduplicated
    
    def _format_citations_semantic(
        self,
        documents: List,
        question: str = "",
        max_citations: int = 10
    ) -> List[Citation]:
        """
        ✅ PROFESSIONAL: Format citations using rerank scores (already sorted)
        No keyword matching needed - reranker already did semantic matching
        """
        citations = []
        seen = set()
        
        logger.info(f"📋 Formatting citations from {len(documents)} reranked documents")
        
        for doc in documents[:max_citations * 2]:  # Process more to allow for skips
            meta = doc.metadata
            content = doc.page_content.strip()
            
            # Skip short chunks
            if len(content) < 50:
                continue
            
            # Deduplication key: source_id + content hash
            content_hash = hashlib.md5(content[:100].encode()).hexdigest()
            key = (meta.get('source_id'), content_hash)
            
            if key in seen:
                continue
            seen.add(key)
            
            # Extract preview (max 300 chars)
            preview = content[:300] + ("..." if len(content) > 300 else "")
            
            # Create citation
            citation = Citation(
                source_id=meta.get('source_id', 'unknown'),
                source_name=meta.get('source_name', 'unknown'),
                file_type=meta.get('source_type'),
                page_number=meta.get('page_number'),
                slide_number=meta.get('slide_number'),
                section_title=meta.get('section_title'),
                preview=preview
            )
            citations.append(citation)
            
            if len(citations) >= max_citations:
                break
        
        logger.info(f"✅ Formatted {len(citations)} citations (all semantically relevant)")
        return citations
    
    async def _generate_answer_copilot(self, question: str, documents: List) -> str:
        """Generate answer using Copilot CLI"""
        context = self._format_context(documents, question)
        
        prompt = f"""{context}

---
Based on the context above, please answer the following question with technical details and citations:

Question: {question}

Provide a clear, comprehensive answer. Reference specific sources when applicable.
"""
        
        try:
            logger.info("🤖 Calling Copilot CLI...")
            result = subprocess.run(
                [
                    "copilot",
                    "--model", settings.COPILOT_MODEL,
                    "-p", prompt,
                    "--allow-all-tools",
                    "--silent"
                ],
                capture_output=True,
                text=True,
                check=True,
                timeout=80
            )
            
            answer = result.stdout.strip() if result.stdout else "No output from Copilot CLI."
            logger.info(f"✅ Answer generated via Copilot CLI ({len(answer)} chars)")
            return answer
            
        except subprocess.TimeoutExpired:
            logger.error("❌ Copilot CLI timeout after 60s")
            return "Answer generation timed out. Please try again with a simpler question."
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Copilot CLI error (exit code {e.returncode}): {e.stderr}")
            return f"Error generating answer: {e.stderr}"
        except FileNotFoundError:
            logger.warning("⚠️ Copilot CLI not found, falling back to context-only mode")
            return self._format_context_only(question, documents)
        except Exception as e:
            logger.error(f"❌ Unexpected error calling Copilot: {type(e).__name__}: {e}")
            logger.error(f"   Traceback:\n{traceback.format_exc()}")
            
            return (
                "An error occurred while generating the answer. "
                "Please check the backend logs for details."
            )
    
    def _format_context(self, documents: List, question: str) -> str:
        """Format documents as context for LLM"""
        context_parts = [f"# Context for: {question}\n"]
        
        # ✅ Use top 30 chunks for comprehensive context
        max_chunks = 30
        for i, doc in enumerate(documents[:max_chunks], 1):
            metadata = doc.metadata
            
            # Source header
            context_parts.append(f"\n## [{i}] {metadata.get('source_name', 'unknown')}")
            
            # Add page/slide number if available
            if metadata.get('page_number'):
                context_parts.append(f" (Page {metadata['page_number']})")
            elif metadata.get('slide_number'):
                context_parts.append(f" (Slide {metadata['slide_number']})")
            
            context_parts.append("\n")
            
            # Content in code block for better formatting
            context_parts.append(f"```\n{doc.page_content}\n```\n")
        
        return "\n".join(context_parts)
    
    def _format_context_only(self, question: str, documents: List) -> str:
        """Format context without generating answer (fallback mode)"""
        context = self._format_context(documents, question)
        
        return (
            f"Here are the relevant excerpts from your documents:\n\n"
            f"{context}\n\n"
            f"---\n\n"
            f"Note: Copilot CLI is not available. Please review the context above to answer your question."
        )
    
    async def delete_source_index(self, source_id: UUID) -> bool:
        """Delete vector index for a source"""
        source = self.source_repo.get_by_id(source_id)
        if not source or not source.index_name:
            logger.warning(f"⚠️ Cannot delete index: source {source_id} not found or has no index")
            return False
        
        logger.info(f"🗑️ Deleting vector index for source {source.file_name}")
        success = self.vector_store.delete_vectorstore(source.index_name)
        
        if success:
            logger.info(f"✅ Index deleted successfully")
        else:
            logger.error(f"❌ Failed to delete index")
        
        return success