import os
import shutil
from typing import List, Optional, Dict, Tuple
from uuid import UUID
from pathlib import Path
from fastapi import UploadFile
from sqlalchemy.orm import Session
from loguru import logger

from app.config import settings
from app.repositories.source_repository import SourceRepository
from app.repositories.notebook_repository import NotebookRepository
from app.services.rag.rag_service import RAGService
from app.models.source import Source  # FIXED: import model instead of schema

class SourceService:
    """Business logic for source operations"""
    
    def __init__(self, db: Session):
        self.db = db
        self.source_repo = SourceRepository(db)
        self.notebook_repo = NotebookRepository(db)
        self.rag_service = RAGService(db)
    
    async def upload_source(
        self,
        notebook_id: UUID,
        user_id: UUID,
        file: UploadFile
    ) -> Optional[Source]:  # FIXED: return Source instead of SourceResponse
        """Upload and index a source file"""
        # Verify notebook ownership
        notebook = self.notebook_repo.get_by_id(notebook_id)
        if not notebook or notebook.user_id != user_id:
            logger.warning(f"Notebook {notebook_id} not found or unauthorized")
            return None
        
        # Validate file size
        content = await file.read()
        file_size = len(content)
        await file.seek(0)
        
        if file_size > settings.MAX_UPLOAD_SIZE:
            logger.warning(f"File too large: {file_size} bytes")
            raise ValueError(f"File size exceeds {settings.MAX_UPLOAD_SIZE} bytes")
        
        # Validate file type
        file_ext = Path(file.filename).suffix.lower()
        allowed_exts = ('.pdf', '.docx', '.docm', '.txt', '.md', '.py', '.java', '.cpp', '.h', '.js', '.ts', '.xlsx', '.xlsm', '.pptx', '.pptm')
        if file_ext not in allowed_exts:
            raise ValueError(f"File type {file_ext} not supported")
        
        try:
            # Save file to storage
            upload_dir = os.path.join(settings.UPLOAD_DIR, str(notebook_id))
            os.makedirs(upload_dir, exist_ok=True)
            
            # Generate unique filename
            import uuid
            unique_filename = f"{uuid.uuid4()}{file_ext}"
            file_path = os.path.join(upload_dir, unique_filename)
            
            # Save file
            with open(file_path, "wb") as f:
                shutil.copyfileobj(file.file, f)
            
            logger.info(f"Saved file to {file_path}")
            
            # Create source record
            source = self.source_repo.create(
                notebook_id=notebook_id,
                file_name=file.filename,
                file_type=file_ext,
                file_size=file_size,
                file_url=file_path,
                status="processing"
            )
            
            # Index source
            await self.rag_service.index_source(source.id, file_path)
            
            # Refresh to get updated status
            self.db.refresh(source)
            
            return source  # FIXED: return source object
            
        except Exception as e:
            logger.error(f"Error uploading source: {e}")
            raise
    
    def get_notebook_sources(self, notebook_id: UUID, user_id: UUID) -> List[Source]:  # FIXED: return List[Source]
        """Get all sources in a notebook"""
        notebook = self.notebook_repo.get_by_id(notebook_id)
        if not notebook or notebook.user_id != user_id:
            return []
        
        sources = self.source_repo.get_by_notebook(notebook_id)
        return sources  # FIXED: return sources directly
    
    async def delete_source(self, source_id: UUID, user_id: UUID) -> bool:
        """Delete a source and its index"""
        source = self.source_repo.get_by_id(source_id)
        if not source:
            return False
        
        # Verify ownership
        notebook = self.notebook_repo.get_by_id(source.notebook_id)
        if not notebook or notebook.user_id != user_id:
            return False
        
        try:
            # Delete vector index
            if source.index_name:
                await self.rag_service.delete_source_index(source.id)
            
            # Delete file
            if os.path.exists(source.file_url):
                os.remove(source.file_url)
            
            # Delete database record
            self.source_repo.delete(source_id)
            
            logger.info(f"Deleted source {source_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting source: {e}")
            return False
    
    async def add_sources_from_path(
        self,
        notebook_id: UUID,
        user_id: UUID,
        path: str,
        recursive: bool = True
    ) -> Dict:
        """
        Add source(s) from local file/folder path
        
        Args:
            notebook_id: Notebook UUID
            user_id: User UUID
            path: Absolute path to file or folder
            recursive: Scan subfolders if True
            
        Returns:
            Dict with total_files, added (list of filenames), failed (list of errors)
        """
        # Verify notebook ownership
        notebook = self.notebook_repo.get_by_id(notebook_id)
        if not notebook or notebook.user_id != user_id:
            logger.warning(f"Notebook {notebook_id} not found or unauthorized")
            raise ValueError("Notebook not found or unauthorized")
        
        # Validate path exists
        if not os.path.exists(path):
            raise ValueError(f"Path does not exist: {path}")
        
        # Collect files to process
        files_to_add = self._collect_files_from_path(path, recursive)
        
        if not files_to_add:
            logger.warning(f"No valid files found in path: {path}")
            return {
                "total_files": 0,
                "added": [],
                "failed": []
            }
        
        logger.info(f"📂 Found {len(files_to_add)} files to add from path: {path}")
        
        # Process each file
        added = []
        failed = []
        
        for file_path in files_to_add:
            try:
                source = await self._add_single_file_from_path(
                    notebook_id,
                    user_id,
                    file_path
                )
                added.append(os.path.basename(file_path))
                logger.info(f"✅ Added: {os.path.basename(file_path)}")
                
            except Exception as e:
                error_msg = str(e)
                failed.append({
                    "file_path": file_path,
                    "error": error_msg
                })
                logger.error(f"❌ Failed to add {file_path}: {error_msg}")
        
        logger.info(f"📊 Summary: {len(added)} added, {len(failed)} failed")
        
        return {
            "total_files": len(files_to_add),
            "added": added,
            "failed": failed
        }
    
    def _collect_files_from_path(
        self,
        path: str,
        recursive: bool = True
    ) -> List[str]:
        """
        Collect all valid files from path
        
        Args:
            path: File or folder path
            recursive: Scan subfolders
            
        Returns:
            List of absolute file paths
        """
        allowed_exts = {'.pdf', '.docx', '.docm', '.txt', '.md', '.py', '.java', '.cpp', '.h', 
                       '.js', '.ts', '.tsx', '.jsx', '.json', '.csv', '.xlsx', '.xlsm', '.pptx', '.pptm'}
        
        files = []
        
        # Single file
        if os.path.isfile(path):
            ext = Path(path).suffix.lower()
            if ext in allowed_exts:
                files.append(os.path.abspath(path))
            else:
                logger.warning(f"⚠️ Unsupported file type: {ext} ({path})")
            return files
        
        # Folder
        if os.path.isdir(path):
            if recursive:
                # Recursive scan
                for root, dirs, filenames in os.walk(path):
                    for filename in filenames:
                        file_path = os.path.join(root, filename)
                        ext = Path(file_path).suffix.lower()
                        if ext in allowed_exts:
                            files.append(os.path.abspath(file_path))
            else:
                # Only current folder
                for item in os.listdir(path):
                    file_path = os.path.join(path, item)
                    if os.path.isfile(file_path):
                        ext = Path(file_path).suffix.lower()
                        if ext in allowed_exts:
                            files.append(os.path.abspath(file_path))
        
        logger.debug(f"📋 Collected {len(files)} valid files from {path}")
        return files
    
    async def _add_single_file_from_path(
        self,
        notebook_id: UUID,
        user_id: UUID,
        file_path: str
    ) -> Source:
        """
        Add a single file from local path
        
        Args:
            notebook_id: Notebook UUID
            user_id: User UUID
            file_path: Absolute path to file
            
        Returns:
            Created Source object
        """
        if not os.path.exists(file_path):
            raise ValueError(f"File not found: {file_path}")
        
        if not os.path.isfile(file_path):
            raise ValueError(f"Not a file: {file_path}")
        
        # Get file info
        file_size = os.path.getsize(file_path)
        file_name = os.path.basename(file_path)
        file_ext = Path(file_path).suffix.lower()
        
        # Validate file size
        if file_size > settings.MAX_UPLOAD_SIZE:
            raise ValueError(f"File too large: {file_size} bytes (max: {settings.MAX_UPLOAD_SIZE})")
        
        # Validate file type
        allowed_exts = ('.pdf', '.docx', '.docm', '.txt', '.md', '.py', '.java', '.cpp', '.h', 
                       '.js', '.ts', '.tsx', '.jsx', '.json', '.csv', '.xlsx', '.xlsm', '.pptx', '.pptm')
        if file_ext not in allowed_exts:
            raise ValueError(f"File type not supported: {file_ext}")
        
        try:
            # Prepare storage directory
            upload_dir = os.path.join(settings.UPLOAD_DIR, str(notebook_id))
            os.makedirs(upload_dir, exist_ok=True)
            
            # Generate unique filename
            import uuid
            unique_filename = f"{uuid.uuid4()}{file_ext}"
            dest_path = os.path.join(upload_dir, unique_filename)
            
            # Copy file to storage
            shutil.copy2(file_path, dest_path)
            logger.debug(f"📋 Copied {file_name} to {dest_path}")
            
            # Create source record
            source = self.source_repo.create(
                notebook_id=notebook_id,
                file_name=file_name,
                file_type=file_ext,
                file_size=file_size,
                file_url=dest_path,
                status="processing"
            )
            
            # Index source (async)
            await self.rag_service.index_source(source.id, dest_path)
            
            # Refresh to get updated status
            self.db.refresh(source)
            
            return source
            
        except Exception as e:
            logger.error(f"❌ Error adding file {file_name}: {e}")
            raise