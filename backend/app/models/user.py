from sqlalchemy import Column, String, DateTime, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from app.core.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    
    # ✅ ADDED: Fields for email/password auth
    password_hash = Column(String(255), nullable=True)  # Nullable because a user may use Google only
    
    # Google OAuth fields (kept as-is, nullable to support both auth types)
    google_id = Column(String(255), unique=True, nullable=True, index=True)
    
    display_name = Column(String(255))
    avatar_url = Column(String(500))
    
    # ✅ ADDED: Email verification
    is_verified = Column(Boolean, default=False)
    verification_token = Column(String(255), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    notebooks = relationship("Notebook", back_populates="user", cascade="all, delete-orphan")
    tokens = relationship("Token", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User {self.email}>"