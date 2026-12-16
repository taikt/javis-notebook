from typing import List
from uuid import UUID
from sqlalchemy.orm import Session
from app.models.message import Message
from app.repositories.base_repository import BaseRepository

class MessageRepository(BaseRepository[Message]):
    def __init__(self, db: Session):
        super().__init__(Message, db)

    def get_by_conversation(self, conversation_id: UUID) -> List[Message]:
        """Get all messages in a conversation"""
        return (
            self.db.query(Message)
            .filter(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc())
            .all()
        )

    def create_user_message(self, conversation_id: UUID, content: str) -> Message:
        """Create a user message"""
        return self.create(conversation_id=conversation_id, role="user", content=content)

    def create_assistant_message(self, conversation_id: UUID, content: str, metadata: dict = None) -> Message:
        """Create an assistant message with optional metadata"""
        return self.create(
            conversation_id=conversation_id,
            role="assistant",
            content=content,
            metadata=metadata or {}
        )