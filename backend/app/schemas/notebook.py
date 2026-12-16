from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class NotebookBase(BaseModel):
    """Base notebook schema"""
    title: str = Field(..., min_length=1, max_length=500)
    description: Optional[str] = None
    emoji: Optional[str] = "📚"

class NotebookCreate(NotebookBase):
    """Schema for creating a notebook"""
    pass

class NotebookUpdate(BaseModel):
    """Schema for updating a notebook"""
    title: Optional[str] = Field(None, min_length=1, max_length=500)
    description: Optional[str] = None
    emoji: Optional[str] = None
    is_featured: Optional[bool] = None

class NotebookResponse(NotebookBase):
    """Schema for notebook response"""
    id: str
    user_id: str
    is_featured: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class NotebookDetailResponse(NotebookResponse):
    """Extended notebook response with source count"""
    source_count: int = 0

class NotebookListResponse(BaseModel):
    """List of notebooks with pagination"""
    notebooks: list[NotebookResponse]
    total: int
    skip: int
    limit: int