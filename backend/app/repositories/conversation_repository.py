from typing import List
from uuid import UUID
from sqlalchemy.orm import Session, joinedload
from app.models.conversation import Conversation
from app.repositories.base_repository import BaseRepository

class ConversationRepository(BaseRepository[Conversation]):
    def __init__(self, db: Session):
        super().__init__(Conversation, db)

    def get_by_notebook(self, notebook_id: UUID) -> List[Conversation]:
        """Get all conversations for a notebook"""
        return (
            self.db.query(Conversation)
            .filter(Conversation.notebook_id == notebook_id)
            .order_by(Conversation.updated_at.desc())
            .all()
        )

    def get_with_messages(self, conversation_id: UUID) -> Conversation:
        """Get conversation with all messages"""
        return (
            self.db.query(Conversation)
            .options(joinedload(Conversation.messages))
            .filter(Conversation.id == conversation_id)
            .first()
        )