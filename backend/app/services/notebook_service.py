from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from loguru import logger

from app.repositories.notebook_repository import NotebookRepository
from app.repositories.source_repository import SourceRepository
from app.schemas.notebook import (
    NotebookCreate,
    NotebookUpdate,
    NotebookResponse,
    NotebookDetailResponse
)

class NotebookService:
    """Business logic for notebook operations"""
    
    def __init__(self, db: Session):
        self.db = db
        self.notebook_repo = NotebookRepository(db)
        self.source_repo = SourceRepository(db)
    
    def create_notebook(self, user_id: UUID, data: NotebookCreate) -> NotebookResponse:
        """Create a new notebook"""
        logger.info(f"Creating notebook '{data.title}' for user {user_id}")
        
        notebook = self.notebook_repo.create(
            user_id=user_id,
            title=data.title,
            description=data.description,
            emoji=data.emoji or "📚"
        )
        
        return NotebookResponse.from_orm(notebook)
    
    def get_user_notebooks(self, user_id: UUID, skip: int = 0, limit: int = 100) -> List[NotebookResponse]:
        """Get all notebooks for a user"""
        notebooks = self.notebook_repo.get_by_user(user_id, skip=skip, limit=limit)
        return [NotebookResponse.from_orm(nb) for nb in notebooks]
    
    def get_notebook_detail(self, notebook_id: UUID, user_id: UUID) -> Optional[NotebookDetailResponse]:
        """Get notebook with source count"""
        notebook = self.notebook_repo.get_by_id(notebook_id)
        
        if not notebook or notebook.user_id != user_id:
            return None
        
        source_count = self.source_repo.count_by_notebook(notebook_id)
        
        response = NotebookDetailResponse.from_orm(notebook)
        response.source_count = source_count
        
        return response
    
    def update_notebook(self, notebook_id: UUID, user_id: UUID, data: NotebookUpdate) -> Optional[NotebookResponse]:
        """Update notebook"""
        notebook = self.notebook_repo.get_by_id(notebook_id)
        
        if not notebook or notebook.user_id != user_id:
            return None
        
        updated = self.notebook_repo.update(
            notebook_id,
            **data.dict(exclude_unset=True)
        )
        
        return NotebookResponse.from_orm(updated) if updated else None
    
    def delete_notebook(self, notebook_id: UUID, user_id: UUID) -> bool:
        """Delete notebook"""
        notebook = self.notebook_repo.get_by_id(notebook_id)
        
        if not notebook or notebook.user_id != user_id:
            return False
        
        logger.info(f"Deleting notebook {notebook_id}")
        return self.notebook_repo.delete(notebook_id)
    
    def get_featured_notebooks(self, limit: int = 10) -> List[NotebookResponse]:
        """Get featured notebooks"""
        notebooks = self.notebook_repo.get_featured(limit=limit)
        return [NotebookResponse.from_orm(nb) for nb in notebooks]