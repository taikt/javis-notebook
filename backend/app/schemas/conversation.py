from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
import uuid

class ConversationCreate(BaseModel):
    title: Optional[str] = Field(default="New Chat", max_length=500)

class ConversationResponse(BaseModel):
    id: uuid.UUID
    notebook_id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True