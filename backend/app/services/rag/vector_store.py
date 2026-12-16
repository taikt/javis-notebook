"""
Vector store management for FAISS
"""
import os
import threading
from typing import List, Optional, Tuple
from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from loguru import logger
from app.config import settings

# Module-level singleton for embeddings (lazy loaded, thread-safe)
_embeddings_singleton: Optional[HuggingFaceEmbeddings] = None
_embeddings_lock = threading.Lock()

def _get_embeddings(model_name: str) -> HuggingFaceEmbeddings:
    """Get or create embeddings singleton (lazy loading)"""
    global _embeddings_singleton
    if _embeddings_singleton is None:
        with _embeddings_lock:
            if _embeddings_singleton is None:
                # ✅ Prefer model_path when available (model already downloaded locally)
                model_name_or_path = settings.EMBEDDING_MODEL_PATH or model_name
                logger.info(f"🔄 Loading embeddings model (singleton): {model_name_or_path}")
                if settings.EMBEDDING_MODEL_PATH:
                    logger.info(f"   📁 Using local model cache: {settings.EMBEDDING_MODEL_PATH}")
                else:
                    logger.info(f"   🌐 Downloading model from HuggingFace: {model_name}")
                
                _embeddings_singleton = HuggingFaceEmbeddings(
                                            model_name=model_name_or_path,
                                            model_kwargs={'device': 'cpu'},
                                            encode_kwargs={'normalize_embeddings': True}
                                        )
                logger.info(f"✅ Embeddings model loaded and cached")
    return _embeddings_singleton

class VectorStoreManager:
    """Manage FAISS vector stores for RAG"""
    
    def __init__(
        self,
        storage_dir: Optional[str] = None,
        embeddings_model: Optional[str] = None
    ):
        self.storage_dir = storage_dir or settings.VECTOR_INDEX_DIR
        self.embeddings_model = embeddings_model or settings.EMBEDDING_MODEL
        
        os.makedirs(self.storage_dir, exist_ok=True)
        
        # ⚡ Do NOT load embeddings here — use lazy loading via _get_embeddings()
        # This avoids loading heavy model on simple GET requests
        self.embeddings = None  # type: Optional[HuggingFaceEmbeddings]
        
        self.vectorstore: Optional[FAISS] = None
        self.current_index_name: Optional[str] = None
        
        logger.debug(f"VectorStoreManager initialized (embeddings not loaded yet)")
    
    def search_with_scores(self, query: str, k: int = 100) -> List[Tuple[Document, float]]:
        """
        Search with similarity scores
        
        Returns:
            List of (Document, score) tuples
        """
        if self.vectorstore is None:
            logger.error("❌ No vector store loaded")
            return []
        
        try:
            # Use similarity_search_with_score for FAISS
            docs_with_scores = self.vectorstore.similarity_search_with_score(query, k=k)
            
            logger.info(f"Found {len(docs_with_scores)} documents with scores")
            
            # FAISS returns (doc, distance), convert distance to similarity
            # Lower distance = higher similarity
            # Convert to similarity: 1 / (1 + distance)
            docs_with_similarity = [
                (doc, 1.0 / (1.0 + dist))
                for doc, dist in docs_with_scores
            ]
            
            return docs_with_similarity
            
        except Exception as e:
            logger.error(f"❌ Error searching with scores: {e}")
            return []
        
    def _get_index_path(self, index_name: str) -> str:
        """Get full path to index directory"""
        return os.path.join(self.storage_dir, index_name)
    
    def create_vectorstore(self, documents: List[Document], index_name: str) -> bool:
        """Create and save a new vector store"""
        if not documents:
            logger.warning("No documents to index")
            return False
        
        try:
            logger.info(f"Creating vector store '{index_name}' with {len(documents)} chunks")
            
            # Lazy load embeddings (singleton)
            embeddings = _get_embeddings(self.embeddings_model)
            vectorstore = FAISS.from_documents(documents, embeddings)
            
            index_path = self._get_index_path(index_name)
            os.makedirs(index_path, exist_ok=True)
            vectorstore.save_local(index_path)
            
            self.vectorstore = vectorstore
            self.current_index_name = index_name
            
            logger.info(f"✅ Vector store '{index_name}' created and saved")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error creating vector store: {e}")
            return False
    
    def load_vectorstore(self, index_name: str) -> bool:
        """Load an existing vector store"""
        # Skip if already loaded
        if self.current_index_name == index_name and self.vectorstore is not None:
            logger.debug(f"Vector store '{index_name}' already loaded")
            return True
        
        index_path = self._get_index_path(index_name)
        
        if not os.path.exists(index_path):
            logger.error(f"❌ Vector store '{index_name}' not found at {index_path}")
            return False
        
        try:
            logger.info(f"Loading vector store '{index_name}'")
            
            # Lazy load embeddings (singleton)
            embeddings = _get_embeddings(self.embeddings_model)
            self.vectorstore = FAISS.load_local(
                index_path,
                embeddings,
                allow_dangerous_deserialization=True
            )
            self.current_index_name = index_name
            
            logger.info(f"✅ Vector store '{index_name}' loaded")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error loading vector store: {e}")
            return False
    
    def search(self, query: str, k: int = 30) -> List[Document]:
        """Search in current vector store"""
        if self.vectorstore is None:
            logger.error("❌ No vector store loaded")
            return []
        
        try:
            docs = self.vectorstore.similarity_search(query, k=k)
            logger.info(f"Found {len(docs)} relevant documents")
            return docs
            
        except Exception as e:
            logger.error(f"❌ Error searching: {e}")
            return []
    
    def delete_vectorstore(self, index_name: str) -> bool:
        """Delete a vector store"""
        index_path = self._get_index_path(index_name)
        
        if not os.path.exists(index_path):
            logger.warning(f"Vector store '{index_name}' does not exist")
            return False
        
        try:
            import shutil
            shutil.rmtree(index_path)
            
            # Clear cache if deleting current store
            if self.current_index_name == index_name:
                self.vectorstore = None
                self.current_index_name = None
            
            logger.info(f"✅ Vector store '{index_name}' deleted")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error deleting vector store: {e}")
            return False