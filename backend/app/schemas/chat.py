from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class Citation(BaseModel):
    """Citation information for a source"""
    source_id: str
    source_name: str
    file_type: Optional[str] = None
    page_number: Optional[int] = None
    slide_number: Optional[int] = None
    section_title: Optional[str] = None
    preview: str = Field(..., description="Preview text from the source")

class ChatRequest(BaseModel):
    """Request to chat with notebook"""
    question: str = Field(..., min_length=1, max_length=5000)
    conversation_id: Optional[str] = None
    top_k: Optional[int] = Field(30, ge=1, le=100)

class ChatResponse(BaseModel):
    """Response from chat"""
    answer: str
    conversation_id: str
    message_id: str
    sources: List[str] = Field(default_factory=list)
    citations: List[Citation] = Field(default_factory=list)
    metadata: Optional[Dict[str, Any]] = None

class MessageResponse(BaseModel):
    """Single message in a conversation"""
    id: str
    conversation_id: str
    role: str
    content: str
    metadata: Optional[Dict[str, Any]] = None
    created_at: datetime
    
    class Config:
        from_attributes = True

class ConversationResponse(BaseModel):
    """Conversation with messages"""
    id: str
    notebook_id: str
    title: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    messages: List[MessageResponse] = Field(default_factory=list)
    
    class Config:
        from_attributes = True

class ConversationListResponse(BaseModel):
    """List of conversations"""
    conversations: List[ConversationResponse]
    total: int