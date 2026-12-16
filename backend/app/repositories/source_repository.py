from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from app.models.source import Source
from app.repositories.base_repository import BaseRepository

class SourceRepository(BaseRepository[Source]):
    def __init__(self, db: Session):
        super().__init__(Source, db)

    def get_by_notebook(self, notebook_id: UUID) -> List[Source]:
        """Get all sources for a notebook"""
        return self.db.query(Source).filter(Source.notebook_id == notebook_id).all()

    def get_indexed_sources(self, notebook_id: UUID) -> List[Source]:
        """Get only indexed sources for a notebook"""
        return (
            self.db.query(Source)
            .filter(Source.notebook_id == notebook_id, Source.status == "indexed")
            .all()
        )

    def count_by_notebook(self, notebook_id: UUID) -> int:
        """Count sources in a notebook"""
        return self.db.query(Source).filter(Source.notebook_id == notebook_id).count()

    def update_status(self, source_id: UUID, status: str, chunk_count: Optional[int] = None, error_message: Optional[str] = None) -> Optional[Source]:
        """Update source indexing status"""
        kwargs = {"status": status}
        if chunk_count is not None:
            kwargs["chunk_count"] = chunk_count
        if error_message is not None:
            kwargs["error_message"] = error_message
        return self.update(source_id, **kwargs)