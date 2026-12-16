from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
from loguru import logger

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.notebook import Notebook
from app.models.source import Source
from app.services.source_service import SourceService  # FIXED: import class instead of function
from app.schemas.source import SourceFromPathRequest, SourceFromPathResponse

router = APIRouter()

class SourceResponse(BaseModel):
    id: str
    notebook_id: str
    file_name: str
    file_type: str
    file_size: int | None
    file_url: str
    status: str
    index_name: str | None
    chunk_count: int | None
    error_message: str | None
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True

    @classmethod
    def from_orm(cls, source: Source):
        """Custom conversion from ORM model"""
        return cls(
            id=str(source.id),
            notebook_id=str(source.notebook_id),
            file_name=source.file_name,
            file_type=source.file_type,
            file_size=source.file_size,
            file_url=source.file_url,
            status=source.status,
            index_name=source.index_name,
            chunk_count=source.chunk_count,
            error_message=source.error_message,
            created_at=source.created_at.isoformat(),
            updated_at=source.updated_at.isoformat()
        )

@router.get("/notebooks/{notebook_id}/sources", response_model=List[SourceResponse])
async def list_sources(
    notebook_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all sources for a notebook"""
    service = SourceService(db)
    sources = service.get_notebook_sources(notebook_id, current_user.id)
    return [SourceResponse.from_orm(s) for s in sources]  # FIXED: convert each source

@router.post("/notebooks/{notebook_id}/sources", response_model=SourceResponse)
async def upload_source_endpoint(
    notebook_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a source file to a notebook"""
    logger.info(f"Uploading source to notebook {notebook_id}: {file.filename}")
    
    service = SourceService(db)
    
    try:
        source = await service.upload_source(notebook_id, current_user.id, file)  # FIXED: renamed variable
        if not source:
            raise HTTPException(status_code=404, detail="Notebook not found")
        return SourceResponse.from_orm(source)  # FIXED: convert to SourceResponse
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Upload failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/notebooks/{notebook_id}/sources/from-path", response_model=SourceFromPathResponse)
async def add_sources_from_path_endpoint(
    notebook_id: str,
    request: SourceFromPathRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Add source(s) from local file/folder path
    
    - **path**: Absolute path to file or folder
    - **recursive**: Scan subfolders recursively (default: True)
    
    Example:
    ```json
    {
        "path": "C:/Users/YourName/Documents/MyFolder",
        "recursive": true
    }
    ```
    """
    logger.info(f"📂 Adding sources from path to notebook {notebook_id}: {request.path}")
    
    service = SourceService(db)
    
    try:
        result = await service.add_sources_from_path(
            notebook_id=notebook_id,
            user_id=current_user.id,
            path=request.path,
            recursive=request.recursive
        )
        
        logger.info(f"✅ Batch add complete: {result['total_files']} files processed")
        
        return SourceFromPathResponse(
            total_files=result['total_files'],
            added=result['added'],
            failed=result['failed']
        )
        
    except ValueError as e:
        logger.error(f"❌ Validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"❌ Batch add failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/sources/{source_id}", response_model=SourceResponse)
async def get_source(
    source_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get a specific source"""
    source = db.query(Source).filter(Source.id == source_id).first()
    
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    
    # Check notebook ownership
    notebook = db.query(Notebook).filter(
        Notebook.id == source.notebook_id,
        Notebook.user_id == current_user.id
    ).first()
    
    if not notebook:
        raise HTTPException(status_code=404, detail="Notebook not found")
    
    return SourceResponse.from_orm(source)

@router.delete("/sources/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_source_endpoint(
    source_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a source"""
    service = SourceService(db)
    
    success = await service.delete_source(source_id, current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="Source not found or unauthorized")
    
    return None