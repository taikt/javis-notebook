from typing import List
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.models.notebook import Notebook
from app.repositories.base_repository import BaseRepository

class NotebookRepository(BaseRepository[Notebook]):
    def __init__(self, db: Session):
        super().__init__(Notebook, db)

    def get_by_user(self, user_id: UUID, skip: int = 0, limit: int = 100) -> List[Notebook]:
        """Get all notebooks for a user"""
        return (
            self.db.query(Notebook)
            .filter(Notebook.user_id == user_id)
            .order_by(desc(Notebook.updated_at))
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_featured(self, limit: int = 10) -> List[Notebook]:
        """Get featured notebooks"""
        return (
            self.db.query(Notebook)
            .filter(Notebook.is_featured == True)
            .order_by(desc(Notebook.created_at))
            .limit(limit)
            .all()
        )

    def count_by_user(self, user_id: UUID) -> int:
        """Count notebooks for a user"""
        return self.db.query(Notebook).filter(Notebook.user_id == user_id).count()