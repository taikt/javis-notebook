from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
from loguru import logger

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.notebook import Notebook
from app.models.conversation import Conversation
from app.schemas.conversation import ConversationCreate, ConversationResponse

router = APIRouter()

# Notebook Schemas
class NotebookCreate(BaseModel):
    title: str
    description: str | None = None
    emoji: str | None = "📘"

class NotebookUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    emoji: str | None = None

class NotebookResponse(BaseModel):
    id: str
    user_id: str
    title: str
    description: str | None
    emoji: str | None
    is_featured: bool
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True

# ==================== Notebook Endpoints ====================

@router.get("", response_model=List[NotebookResponse])
async def list_notebooks(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all notebooks for current user"""
    logger.info(f"📚 Fetching notebooks for user {current_user.email}")
    notebooks = db.query(Notebook).filter(
        Notebook.user_id == current_user.id
    ).order_by(Notebook.updated_at.desc()).limit(100).all()
    
    logger.info(f"✅ Found {len(notebooks)} notebooks")
    
    return [
        NotebookResponse(
            id=str(nb.id),
            user_id=str(nb.user_id),
            title=nb.title,
            description=nb.description,
            emoji=nb.emoji,
            is_featured=nb.is_featured,
            created_at=nb.created_at.isoformat(),
            updated_at=nb.updated_at.isoformat()
        )
        for nb in notebooks
    ]

@router.post("", response_model=NotebookResponse, status_code=status.HTTP_201_CREATED)
async def create_notebook(
    notebook: NotebookCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new notebook"""
    logger.info(f"📝 Creating notebook '{notebook.title}' for user {current_user.email}")
    
    new_notebook = Notebook(
        user_id=current_user.id,
        title=notebook.title,
        description=notebook.description,
        emoji=notebook.emoji or "📘"
    )
    
    db.add(new_notebook)
    db.commit()
    db.refresh(new_notebook)
    
    logger.info(f"✅ Notebook created: {new_notebook.id}")
    
    return NotebookResponse(
        id=str(new_notebook.id),
        user_id=str(new_notebook.user_id),
        title=new_notebook.title,
        description=new_notebook.description,
        emoji=new_notebook.emoji,
        is_featured=new_notebook.is_featured,
        created_at=new_notebook.created_at.isoformat(),
        updated_at=new_notebook.updated_at.isoformat()
    )

@router.get("/{notebook_id}", response_model=NotebookResponse)
async def get_notebook(
    notebook_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get a specific notebook"""
    logger.info(f"🔍 Fetching notebook {notebook_id}")
    notebook = db.query(Notebook).filter(
        Notebook.id == notebook_id,
        Notebook.user_id == current_user.id
    ).first()
    
    if not notebook:
        logger.warning(f"❌ Notebook not found: {notebook_id}")
        raise HTTPException(status_code=404, detail="Notebook not found")
    
    logger.info(f"✅ Notebook found: {notebook.title}")
    return NotebookResponse(
        id=str(notebook.id),
        user_id=str(notebook.user_id),
        title=notebook.title,
        description=notebook.description,
        emoji=notebook.emoji,
        is_featured=notebook.is_featured,
        created_at=notebook.created_at.isoformat(),
        updated_at=notebook.updated_at.isoformat()
    )

@router.put("/{notebook_id}", response_model=NotebookResponse)
async def update_notebook(
    notebook_id: str,
    update: NotebookUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update a notebook"""
    logger.info(f"✏️ Updating notebook {notebook_id}")
    notebook = db.query(Notebook).filter(
        Notebook.id == notebook_id,
        Notebook.user_id == current_user.id
    ).first()
    
    if not notebook:
        logger.warning(f"❌ Notebook not found: {notebook_id}")
        raise HTTPException(status_code=404, detail="Notebook not found")
    
    if update.title is not None:
        notebook.title = update.title
    if update.description is not None:
        notebook.description = update.description
    if update.emoji is not None:
        notebook.emoji = update.emoji
    
    db.commit()
    db.refresh(notebook)
    
    logger.info(f"✅ Notebook updated: {notebook_id}")
    return NotebookResponse(
        id=str(notebook.id),
        user_id=str(notebook.user_id),
        title=notebook.title,
        description=notebook.description,
        emoji=notebook.emoji,
        is_featured=notebook.is_featured,
        created_at=notebook.created_at.isoformat(),
        updated_at=notebook.updated_at.isoformat()
    )

@router.delete("/{notebook_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_notebook(
    notebook_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a notebook"""
    logger.info(f"🗑️ Deleting notebook {notebook_id}")
    notebook = db.query(Notebook).filter(
        Notebook.id == notebook_id,
        Notebook.user_id == current_user.id
    ).first()
    
    if not notebook:
        logger.warning(f"❌ Notebook not found: {notebook_id}")
        raise HTTPException(status_code=404, detail="Notebook not found")
    
    db.delete(notebook)
    db.commit()
    
    logger.info(f"✅ Notebook deleted: {notebook_id}")
    return None

# ==================== Conversation Endpoints ====================

@router.post("/{notebook_id}/conversations", response_model=ConversationResponse)
async def create_conversation(
    notebook_id: str,
    conversation_data: ConversationCreate = ConversationCreate(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new conversation in a notebook"""
    logger.info(f"💬 Creating conversation in notebook {notebook_id}")
    logger.debug(f"Conversation data: {conversation_data}")
    
    # Verify notebook exists and belongs to user
    notebook = db.query(Notebook).filter(
        Notebook.id == notebook_id,
        Notebook.user_id == current_user.id
    ).first()
    
    if not notebook:
        logger.warning(f"❌ Notebook not found: {notebook_id}")
        raise HTTPException(status_code=404, detail="Notebook not found")
    
    # Create conversation
    conversation = Conversation(
        notebook_id=notebook_id,
        title=conversation_data.title or "New Chat"
    )
    
    try:
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
        logger.info(f"✅ Conversation created: {conversation.id}")
    except Exception as e:
        db.rollback()
        logger.error(f"❌ Failed to create conversation: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create conversation: {str(e)}")
    
    return conversation

@router.get("/{notebook_id}/conversations", response_model=List[ConversationResponse])
async def get_conversations(
    notebook_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all conversations in a notebook"""
    logger.info(f"📋 Fetching conversations for notebook {notebook_id}")
    
    # Verify notebook exists and belongs to user
    notebook = db.query(Notebook).filter(
        Notebook.id == notebook_id,
        Notebook.user_id == current_user.id
    ).first()
    
    if not notebook:
        logger.warning(f"❌ Notebook not found: {notebook_id}")
        raise HTTPException(status_code=404, detail="Notebook not found")
    
    conversations = db.query(Conversation).filter(
        Conversation.notebook_id == notebook_id
    ).order_by(Conversation.updated_at.desc()).all()
    
    logger.info(f"✅ Found {len(conversations)} conversations")
    return conversations