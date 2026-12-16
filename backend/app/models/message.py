from sqlalchemy import Column, String, DateTime, ForeignKey, Text, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from app.core.database import Base

class Message(Base):
    __tablename__ = "messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # "user" or "assistant"
    content = Column(Text, nullable=False)
    
    # ✅ NEW: Async processing fields
    status = Column(String(20), default="completed", nullable=False)  # "processing" | "completed" | "error"
    error = Column(Text, nullable=True)  # Error message if status="error"
    
    # ✅ FIX: Rename 'metadata' → 'message_metadata' (avoid SQLAlchemy conflict)
    message_metadata = Column('metadata', JSON, nullable=True)  # Store sources, citations, etc.
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    conversation = relationship("Conversation", back_populates="messages")

    def __repr__(self):
        return f"<Message {self.role}: {self.content[:50]}...>"
    
    def to_dict(self):
        """Convert to dictionary for API responses"""
        return {
            "id": str(self.id),
            "conversation_id": str(self.conversation_id),
            "role": self.role,
            "content": self.content,
            "status": self.status,
            "error": self.error,
            "metadata": self.message_metadata,  # ✅ Return as 'metadata' in API
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }