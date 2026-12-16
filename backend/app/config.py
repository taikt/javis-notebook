from pydantic_settings import BaseSettings
from typing import List, Optional

class Settings(BaseSettings):
    # App
    APP_NAME: str = "JavisNotebook"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # URLs
    FRONTEND_URL: str = "http://localhost:3000"
    
    # Database
    DATABASE_URL: str
    DATABASE_POOL_SIZE: int = 5
    DATABASE_MAX_OVERFLOW: int = 10
    
    # Redis
    REDIS_URL: str
    REDIS_CACHE_TTL: int = 3600
    
    # JWT
    SECRET_KEY: Optional[str] = None
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080
    
    # Google OAuth
    GOOGLE_CLIENT_ID: str
    GOOGLE_CLIENT_SECRET: str
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/google/callback"
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]
    
    # Storage
    UPLOAD_DIR: str = "./storage/uploads"
    VECTOR_INDEX_DIR: str = "./storage/vector_indexes"
    MAX_UPLOAD_SIZE: int = 52428800
    
    # RAG
    EMBEDDING_MODEL: str = "paraphrase-multilingual-MiniLM-L12-v2"
    EMBEDDING_MODEL_PATH: Optional[str] = None  # Path to local embedding model cache (if already downloaded)
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    TOP_K: int = 30
    
    # LLM Settings
    USE_COPILOT_CLI: bool = True # False or True
    COPILOT_MODEL: str = "gpt-4.1"

    # ✅ Reranking settings (FIXED model name)
    RERANK_MODEL: str = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"  # ✅ FIXED
    RERANK_MODEL_PATH: Optional[str] = None  # Path to local rerank model cache (if already downloaded)
    RERANK_TOP_K: int = 30
    RERANK_THRESHOLD: float = 0.0  # Works well with multilingual model
    
    # ✅ Retrieval settings
    RETRIEVAL_TOP_K: int = 100  # Get 100 candidates before reranking

    # pydantic v2 config: load .env and allow extra env keys
    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "allow",
        "case_sensitive": True,
    }

settings = Settings()