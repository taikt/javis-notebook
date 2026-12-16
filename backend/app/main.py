import logging
import sys
import os
from fastapi import FastAPI, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.config import settings
from app.core.database import engine, Base
from app.api.v1 import auth, notebooks, sources, chat, health
from app.api.v1 import settings as settings_router

# Configure logging with UTF-8 support
import io
logger.remove()
logger.add(
    lambda msg: sys.stdout.buffer.write(msg.encode('utf-8', errors='replace')),
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
    level="DEBUG" if settings.DEBUG else "INFO"
)

# Create tables
logger.info("Creating database tables...")
Base.metadata.create_all(bind=engine)

# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
    docs_url="/api/docs",  # Force enable
    redoc_url="/api/redoc"  # Force enable
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exception handlers
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": str(exc)}
    )

# Startup event
@app.on_event("startup")
async def startup():
    logger.info(f"🚀 Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"Debug mode: {settings.DEBUG}")
    
    # Create storage directories
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    os.makedirs(settings.VECTOR_INDEX_DIR, exist_ok=True)
    logger.info(f"✅ Storage directories ready")

# Shutdown event
@app.on_event("shutdown")
async def shutdown():
    logger.info("👋 Shutting down...")

# Create API v1 router
api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(health.router, prefix="/health", tags=["Health"])
api_v1_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_v1_router.include_router(notebooks.router, prefix="/notebooks", tags=["Notebooks"])
api_v1_router.include_router(sources.router, prefix="", tags=["Sources"])
api_v1_router.include_router(chat.router, prefix="", tags=["Chat"])
api_v1_router.include_router(settings_router.router, prefix="/settings", tags=["settings"])

# Include API v1 router
app.include_router(api_v1_router)

# Root endpoint
@app.get("/")
async def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/api/docs" if settings.DEBUG else None
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )