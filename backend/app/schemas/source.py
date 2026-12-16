from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class SourceBase(BaseModel):
    """Base source schema"""
    file_name: str
    file_type: str
    file_size: Optional[int] = None

class SourceFromPathRequest(BaseModel):
    """Request to add source from local file/folder path"""
    path: str = Field(..., description="Absolute path to file or folder")
    recursive: bool = Field(default=True, description="Scan subfolders recursively")
    
class SourceFromPathResponse(BaseModel):
    """Response for add from path operation"""
    total_files: int
    added: List[str]
    failed: List[dict]  # List of {file_path, error}

class SourceCreate(SourceBase):
    """Schema for creating a source"""
    notebook_id: str

class SourceUpdate(BaseModel):
    """Schema for updating source"""
    status: Optional[str] = None
    chunk_count: Optional[int] = None
    error_message: Optional[str] = None

class SourceResponse(SourceBase):
    """Schema for source response"""
    id: str
    notebook_id: str
    file_url: str
    status: str
    index_name: Optional[str] = None
    chunk_count: int = 0
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class SourceListResponse(BaseModel):
    """List of sources"""
    sources: list[SourceResponse]
    total: int