"""
Cross-encoder reranker for improving retrieval precision
Supports multilingual queries (100+ languages)
"""
import threading
from typing import List, Tuple, Optional
from loguru import logger
from app.config import settings  # ✅ Import settings to read config

# Lazy imports to avoid loading heavy deps at module import
_reranker_singleton = None
_reranker_lock = threading.Lock()

def _get_reranker(model_name: str = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"):
    """
    Get or create reranker singleton (lazy loading, thread-safe)
    
    Default model: mmarco-mMiniLMv2-L12-H384-v1
    - Supports 100+ languages including Vietnamese, Chinese, Japanese, etc.
    - Trained on multilingual MS MARCO dataset
    - Better for non-English queries than monolingual models
    - Model size: ~470MB
    - HuggingFace: https://huggingface.co/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1
    """
    global _reranker_singleton
    if _reranker_singleton is None:
        with _reranker_lock:
            if _reranker_singleton is None:
                try:
                    from sentence_transformers import CrossEncoder
                    
                    # ✅ Prefer model_path when available (model already downloaded locally)
                    model_name_or_path = settings.RERANK_MODEL_PATH or model_name
                    logger.info(f"🔄 Loading reranker model (singleton): {model_name_or_path}")
                    if settings.RERANK_MODEL_PATH:
                        logger.info(f"   📁 Using local model cache: {settings.RERANK_MODEL_PATH}")
                    else:
                        logger.info(f"   🌐 Downloading model from HuggingFace: {model_name}")
                    
                    _reranker_singleton = CrossEncoder(model_name_or_path, max_length=512)
                    logger.info(f"✅ Reranker model loaded and cached")
                except Exception as e:
                    logger.error(f"❌ Failed to load reranker: {e}")
                    _reranker_singleton = None
    return _reranker_singleton


class Reranker:
    """Cross-encoder reranker for RAG"""
    
    def __init__(self, model_name: str = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"):
        """
        Initialize reranker
        
        Args:
            model_name: HuggingFace model name for cross-encoder
                       Default: multilingual model supporting 100+ languages
        """
        self.model_name = model_name
        self.model = None  # Lazy load
    
    def rerank(
        self,
        query: str,
        documents: List[Tuple[str, dict]],
        top_k: int = 10,
        score_threshold: float = 0.0
    ) -> List[Tuple[float, str, dict]]:
        """
        Rerank documents using cross-encoder
        
        Args:
            query: User question (any language)
            documents: List of (content, metadata) tuples
            top_k: Number of top results to return
            score_threshold: Minimum score to include
                           - For multilingual model: 0.0 works well
                           - For English-only model: -5.0 to -10.0 for non-English
        
        Returns:
            List of (score, content, metadata) sorted by score descending
        """
        if not documents:
            logger.warning("⚠️ No documents to rerank")
            return []
        
        # Lazy load model
        if self.model is None:
            self.model = _get_reranker(self.model_name)
        
        if self.model is None:
            logger.warning("⚠️ Reranker not available, returning original order")
            return [(0.5, content, meta) for content, meta in documents[:top_k]]
        
        try:
            # ✅ Validate documents structure
            if not all(isinstance(doc, tuple) and len(doc) == 2 for doc in documents):
                logger.error(f"❌ Invalid documents format: expected List[Tuple[str, dict]]")
                return [(0.5, content, meta) for content, meta in documents[:top_k]]
            
            # ✅ Filter out invalid/short content
            valid_documents = []
            filtered_count = 0
            
            for content, meta in documents:
                if not content or not isinstance(content, str):
                    filtered_count += 1
                    logger.debug(f"   ⏭️ Skipping invalid content (type: {type(content)})")
                    continue
                
                content_stripped = content.strip()
                if len(content_stripped) < 50:
                    filtered_count += 1
                    logger.debug(f"   ⏭️ Skipping short content ({len(content_stripped)} chars)")
                    continue
                
                valid_documents.append((content, meta))
            
            if filtered_count > 0:
                logger.warning(f"⚠️ Filtered {filtered_count} invalid/short documents before reranking")
            
            if not valid_documents:
                logger.error("❌ No valid documents left after filtering")
                return []
            
            # Prepare pairs for cross-encoder
            pairs = [(query, content) for content, _ in valid_documents]
            
            logger.info(f"🔄 Reranking {len(valid_documents)} valid documents...")
            logger.debug(f"   Query: {query[:100]}")
            logger.debug(f"   First content length: {len(pairs[0][1])}")
            logger.debug(f"   First content: {pairs[0][1][:150]}...")
            
            # Get scores from cross-encoder
            scores = self.model.predict(pairs)
            
            # ✅ Validate scores
            if len(scores) != len(valid_documents):
                logger.error(f"❌ Scores length mismatch: {len(scores)} != {len(valid_documents)}")
                return [(0.5, content, meta) for content, meta in valid_documents[:top_k]]
            
            # Combine scores with documents
            scored_docs = [
                (float(score), content, meta)
                for score, (content, meta) in zip(scores, valid_documents)
                if score >= score_threshold
            ]
            
            # Sort by score descending
            scored_docs.sort(reverse=True, key=lambda x: x[0])
            
            if scored_docs:
                logger.info(f"✅ Reranked successfully:")
                logger.info(f"   Top score: {scored_docs[0][0]:.3f}")
                logger.info(f"   Top 5 scores: {[round(s[0], 3) for s in scored_docs[:5]]}")
                logger.info(f"   Filtered {len(valid_documents) - len(scored_docs)} below threshold ({score_threshold})")
            else:
                logger.warning(f"⚠️ No documents passed score threshold ({score_threshold})")
                logger.warning(f"   All scores were below threshold - consider lowering threshold")
                # Log actual score range for debugging
                if len(scores) > 0:
                    all_scored = [(float(s), c, m) for s, (c, m) in zip(scores, valid_documents)]
                    all_scored.sort(reverse=True, key=lambda x: x[0])
                    logger.debug(f"   Actual score range: {all_scored[0][0]:.3f} to {all_scored[-1][0]:.3f}")
                    logger.debug(f"   Top 5 actual scores: {[round(s[0], 3) for s in all_scored[:5]]}")
            
            return scored_docs[:top_k]
            
        except Exception as e:
            logger.error(f"❌ Reranking failed: {type(e).__name__}: {e}")
            logger.error(f"   Documents count: {len(documents)}")
            logger.error(f"   Query: {query[:100]}")
            
            # Debug: print first doc
            if documents:
                try:
                    first_doc = documents[0]
                    logger.debug(f"   First doc type: {type(first_doc)}")
                    if isinstance(first_doc, tuple) and len(first_doc) >= 2:
                        logger.debug(f"   First content type: {type(first_doc[0])}")
                        logger.debug(f"   First content length: {len(first_doc[0]) if hasattr(first_doc[0], '__len__') else 'N/A'}")
                except:
                    pass
            
            # Fallback: return with dummy scores
            logger.warning("⚠️ Returning fallback results with neutral scores")
            return [(0.5, content, meta) for content, meta in documents[:top_k]]