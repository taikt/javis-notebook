"""
Document loader and chunker for RAG
Supports: PDF, DOCX, TXT, MD, XLSX, PPTX, code files
"""
import os
from typing import List, Optional
from pathlib import Path
from loguru import logger

from langchain_core.documents import Document
from langchain_community.document_loaders import (
    PyMuPDFLoader,
    Docx2txtLoader,
    TextLoader,
    UnstructuredPowerPointLoader,
    UnstructuredExcelLoader
)
from langchain_text_splitters import RecursiveCharacterTextSplitter

class CodeLoader:
    """Load and chunk documents for RAG"""
    
    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        adaptive_chunking: bool = True
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.adaptive_chunking = adaptive_chunking
        
        # Text splitter
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        
        logger.info(f"📚 CodeLoader initialized: chunk_size={chunk_size}, chunk_overlap={chunk_overlap}")
    
    def load_single_file(self, file_path: str) -> List[Document]:
        """Load a single file and filter corrupted pages"""
        file_ext = Path(file_path).suffix.lower()
        
        try:
            logger.info(f"📄 Loading file: {file_path} (type: {file_ext})")
            
            # Select appropriate loader
            if file_ext == '.pdf':
                loader = PyMuPDFLoader(file_path)
            elif file_ext == '.docx' or file_ext == '.docm':
                loader = Docx2txtLoader(file_path)
            elif file_ext == '.pptx' or file_ext == '.pptm':
                loader = UnstructuredPowerPointLoader(file_path)
            elif file_ext == '.xlsx' or file_ext == '.xlsm':
                loader = UnstructuredExcelLoader(file_path)
            elif file_ext in ['.txt', '.md', '.py', '.java', '.cpp', '.h', '.js', '.ts', '.json', '.yaml', '.yml']:
                loader = TextLoader(file_path, encoding='utf-8')
            else:
                logger.warning(f"⚠️ Unsupported file type: {file_ext}")
                return []
            
            # Load documents
            documents = loader.load()
            
            logger.info(f"   📄 Loaded {len(documents)} raw pages")
            
            # ✅ FILTER: Remove corrupted/short pages (< 50 chars)
            valid_documents = []
            corrupted_count = 0
            
            for i, doc in enumerate(documents):
                content = doc.page_content.strip()
                content_length = len(content)
                
                # Skip pages with less than 50 chars (likely page numbers, headers, etc.)
                if content_length < 50:
                    corrupted_count += 1
                    logger.debug(f"   ⏭️ Skipping page {i+1} (only {content_length} chars): '{content[:30]}'")
                    continue
                
                valid_documents.append(doc)
            
            if corrupted_count > 0:
                logger.warning(f"   🗑️ Filtered out {corrupted_count} corrupted/short pages")
            
            logger.info(f"   ✅ Kept {len(valid_documents)} valid pages")
            
            return valid_documents
            
        except Exception as e:
            logger.error(f"❌ Error loading {file_path}: {type(e).__name__}: {e}")
            import traceback
            logger.error(f"   Traceback:\n{traceback.format_exc()}")
            return []
    
    def load_codebase(self, directory: str) -> List[Document]:
        """Load all supported files from a directory"""
        all_documents = []
        
        logger.info(f"📂 Loading codebase from directory: {directory}")
        
        for root, dirs, files in os.walk(directory):
            for file in files:
                file_path = os.path.join(root, file)
                docs = self.load_single_file(file_path)
                all_documents.extend(docs)
        
        logger.info(f"✅ Loaded {len(all_documents)} total documents from {directory}")
        return all_documents
    
    def chunk_documents(self, documents: List[Document]) -> List[Document]:
        """Chunk documents into smaller pieces"""
        if not documents:
            logger.warning("⚠️ No documents to chunk")
            return []
        
        logger.info(f"✂️ Chunking {len(documents)} documents...")
        
        total_chars = sum(len(doc.page_content) for doc in documents)
        logger.debug(f"   Total input: {total_chars:,} characters")
        
        # Split into chunks
        chunks = self.text_splitter.split_documents(documents)
        
        # ✅ FILTER: Remove empty chunks
        valid_chunks = [c for c in chunks if len(c.page_content.strip()) >= 50]
        
        if len(valid_chunks) < len(chunks):
            removed = len(chunks) - len(valid_chunks)
            logger.warning(f"   🗑️ Removed {removed} empty/short chunks")
        
        logger.info(f"✅ Created {len(valid_chunks)} valid chunks")
        
        # Debug: Log first chunk
        if valid_chunks:
            logger.debug(f"   First chunk length: {len(valid_chunks[0].page_content)}")
            logger.debug(f"   First chunk preview: {valid_chunks[0].page_content[:100]}...")
        
        return valid_chunks
    
    def load_and_chunk(self, path: str) -> List[Document]:
        """Load and chunk in one step"""
        logger.info(f"📥 Loading and chunking: {path}")
        
        if os.path.isfile(path):
            documents = self.load_single_file(path)
        elif os.path.isdir(path):
            documents = self.load_codebase(path)
        else:
            logger.error(f"❌ Path not found: {path}")
            return []
        
        if not documents:
            logger.warning(f"⚠️ No valid documents loaded from {path}")
            return []
        
        chunks = self.chunk_documents(documents)
        
        logger.info(f"✅ Final: {len(chunks)} chunks ready for indexing")
        return chunks