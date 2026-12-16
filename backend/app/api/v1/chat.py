from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
import uuid
from datetime import datetime
from pydantic import BaseModel, Field
from loguru import logger
import traceback

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.notebook import Notebook
from app.models.conversation import Conversation
from app.models.message import Message

router = APIRouter()

# ==================== Request/Response Models ====================

class CreateConversationRequest(BaseModel):
    title: Optional[str] = "New Chat"

class ConversationResponse(BaseModel):
    id: str
    notebook_id: str
    title: str
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True

class MessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=5000)
    source_ids: Optional[List[str]] = None

# ✅ FIXED: Add proper Citation model for response
class CitationResponse(BaseModel):
    source_id: str
    source_name: str
    file_type: Optional[str] = None
    page_number: Optional[int] = None
    slide_number: Optional[int] = None
    section_title: Optional[str] = None
    preview: str

class MessageResponse(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    status: str = "completed"
    error: Optional[str] = None
    created_at: str
    metadata: Optional[dict] = None  # ✅ Return full metadata with citations

    class Config:
        from_attributes = True

class AsyncMessageResponse(BaseModel):
    user_message: MessageResponse
    assistant_message: MessageResponse

# ==================== Background Task ====================

async def process_message_async(
    db: Session,
    conversation_id: UUID,
    assistant_message_id: UUID,
    user_question: str,
    notebook_id: UUID,
    source_ids: Optional[List[str]] = None
):
    """Background task to process RAG query"""
    logger.info(f"🔄 [Background] Processing message {assistant_message_id}")
    
    if source_ids:
        logger.info(f"   🎯 Using {len(source_ids)} selected sources")
    else:
        logger.info(f"   🌐 Using all available sources")
    
    try:
        from app.services.rag.rag_service import RAGService
        rag_service = RAGService(db)
        
        logger.info(f"🤖 [Background] Calling RAG service...")
        rag_response = await rag_service.query_notebook(
            notebook_id=notebook_id,
            question=user_question,
            top_k=30,
            source_ids=source_ids
        )
        
        logger.info(f"✅ [Background] RAG response: {len(rag_response.get('answer', ''))} chars, {len(rag_response.get('citations', []))} citations")
        
        # Update assistant message
        assistant_message = db.query(Message).filter(Message.id == assistant_message_id).first()
        
        if assistant_message:
            assistant_message.content = rag_response['answer']
            assistant_message.status = "completed"
            
            # ✅ FIXED: Properly serialize Citation objects
            citations_data = []
            for c in rag_response.get('citations', []):
                # Handle both Citation objects and dicts
                if hasattr(c, '__dict__'):
                    # It's a Pydantic model
                    citation_dict = {
                        'source_id': c.source_id,
                        'source_name': c.source_name,
                        'file_type': c.file_type,
                        'page_number': c.page_number,
                        'slide_number': c.slide_number,
                        'section_title': c.section_title,
                        'preview': c.preview
                    }
                else:
                    # Already a dict
                    citation_dict = c
                
                citations_data.append(citation_dict)
                
                # ✅ Debug log
                logger.debug(f"   Citation: {citation_dict.get('source_name')} - preview: {citation_dict.get('preview', '')[:50]}...")
            
            assistant_message.message_metadata = {
                'sources': rag_response.get('sources', []),
                'citations': citations_data,
                'used_source_filter': source_ids is not None,
                'selected_source_ids': source_ids if source_ids else []
            }
            assistant_message.updated_at = datetime.utcnow()
            
            db.commit()
            db.refresh(assistant_message)
            
            logger.info(f"✅ [Background] Message updated with {len(citations_data)} citations")
            logger.info(f"   First citation keys: {list(citations_data[0].keys()) if citations_data else []}")
        else:
            logger.error(f"❌ [Background] Message {assistant_message_id} not found")
            
    except Exception as e:
        logger.error(f"❌ [Background] Failed: {type(e).__name__}: {str(e)}")
        logger.error(f"   Traceback:\n{traceback.format_exc()}")
        
        assistant_message = db.query(Message).filter(Message.id == assistant_message_id).first()
        if assistant_message:
            assistant_message.status = "error"
            assistant_message.error = str(e)
            assistant_message.content = f"Sorry, error: {str(e)}"
            assistant_message.updated_at = datetime.utcnow()
            db.commit()

# ==================== Endpoints ====================

@router.post("/notebooks/{notebook_id}/conversations", response_model=ConversationResponse)
async def create_conversation(
    notebook_id: UUID,
    request: CreateConversationRequest = CreateConversationRequest(),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new conversation"""
    logger.info(f"💬 Creating conversation in notebook {notebook_id}")
    
    notebook = db.query(Notebook).filter(
        Notebook.id == notebook_id,
        Notebook.user_id == current_user.id
    ).first()
    
    if not notebook:
        raise HTTPException(status_code=404, detail="Notebook not found")
    
    conversation = Conversation(
        id=uuid.uuid4(),
        notebook_id=notebook_id,
        title=request.title or "New Chat",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    
    return ConversationResponse(
        id=str(conversation.id),
        notebook_id=str(conversation.notebook_id),
        title=conversation.title,
        created_at=conversation.created_at.isoformat(),
        updated_at=conversation.updated_at.isoformat()
    )

@router.get("/notebooks/{notebook_id}/conversations", response_model=List[ConversationResponse])
async def get_conversations(
    notebook_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all conversations"""
    logger.info(f"📋 Fetching conversations for notebook {notebook_id}")
    
    notebook = db.query(Notebook).filter(
        Notebook.id == notebook_id,
        Notebook.user_id == current_user.id
    ).first()
    
    if not notebook:
        raise HTTPException(status_code=404, detail="Notebook not found")
    
    conversations = db.query(Conversation).filter(
        Conversation.notebook_id == notebook_id
    ).order_by(Conversation.updated_at.desc()).all()
    
    logger.info(f"✅ Found {len(conversations)} conversations")
    
    return [
        ConversationResponse(
            id=str(c.id),
            notebook_id=str(c.notebook_id),
            title=c.title,
            created_at=c.created_at.isoformat(),
            updated_at=c.updated_at.isoformat()
        )
        for c in conversations
    ]

@router.get("/conversations/{conversation_id}/messages", response_model=List[MessageResponse])
async def get_messages(
    conversation_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all messages"""
    logger.info(f"📋 Fetching messages for conversation {conversation_id}")
    
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    if conversation.notebook.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.created_at.asc()).all()
    
    logger.info(f"✅ Found {len(messages)} messages")
    
    # ✅ FIXED: Return metadata with citations
    return [
        MessageResponse(
            id=str(msg.id),
            conversation_id=str(msg.conversation_id),
            role=msg.role,
            content=msg.content,
            status=msg.status,
            error=msg.error,
            created_at=msg.created_at.isoformat(),
            metadata=msg.message_metadata  # ✅ Return full metadata
        )
        for msg in messages
    ]

@router.post("/conversations/{conversation_id}/messages/async", response_model=AsyncMessageResponse)
async def send_message_async(
    conversation_id: UUID,
    message_data: MessageCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Send message asynchronously"""
    logger.info(f"💬 [Async] Sending message to {conversation_id}")
    logger.info(f"   📊 Content: {len(message_data.content)} chars")
    
    if message_data.source_ids:
        logger.info(f"   🎯 Source IDs: {message_data.source_ids}")
    
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    if conversation.notebook.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Create user message
    user_message = Message(
        id=uuid.uuid4(),
        conversation_id=conversation_id,
        role='user',
        content=message_data.content,
        status="completed",
        created_at=datetime.utcnow()
    )
    
    db.add(user_message)
    db.commit()
    db.refresh(user_message)
    logger.info(f"✅ [Async] User message: {user_message.id}")
    
    # Create placeholder assistant message
    assistant_message = Message(
        id=uuid.uuid4(),
        conversation_id=conversation_id,
        role='assistant',
        content="",
        status="processing",
        created_at=datetime.utcnow()
    )
    
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)
    logger.info(f"✅ [Async] Assistant placeholder: {assistant_message.id}")
    
    # Background task
    background_tasks.add_task(
        process_message_async,
        db,
        conversation_id,
        assistant_message.id,
        message_data.content,
        conversation.notebook_id,
        message_data.source_ids
    )
    
    logger.info(f"🔄 [Async] Background task scheduled")
    
    return AsyncMessageResponse(
        user_message=MessageResponse(
            id=str(user_message.id),
            conversation_id=str(user_message.conversation_id),
            role=user_message.role,
            content=user_message.content,
            status=user_message.status,
            created_at=user_message.created_at.isoformat(),
            metadata=None
        ),
        assistant_message=MessageResponse(
            id=str(assistant_message.id),
            conversation_id=str(assistant_message.conversation_id),
            role=assistant_message.role,
            content=assistant_message.content,
            status=assistant_message.status,
            created_at=assistant_message.created_at.isoformat(),
            metadata=None
        )
    )

@router.get("/messages/{message_id}/status", response_model=MessageResponse)
async def get_message_status(
    message_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get message status (for polling)"""
    message = db.query(Message).filter(Message.id == message_id).first()
    
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    if message.conversation.notebook.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # ✅ FIXED: Return metadata with citations
    return MessageResponse(
        id=str(message.id),
        conversation_id=str(message.conversation_id),
        role=message.role,
        content=message.content,
        status=message.status,
        error=message.error,
        created_at=message.created_at.isoformat(),
        metadata=message.message_metadata  # ✅ Return full metadata
    )

@router.delete("/conversations/{conversation_id}/messages", status_code=status.HTTP_204_NO_CONTENT)
async def clear_conversation_messages(
    conversation_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Clear all messages in a conversation"""
    logger.info(f"🗑️ Clearing messages for conversation {conversation_id}")
    
    # Verify conversation exists and user owns it
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    # Verify ownership
    if conversation.notebook.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Delete all messages
    deleted_count = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).delete()
    
    db.commit()
    
    logger.info(f"✅ Deleted {deleted_count} messages from conversation {conversation_id}")
    
    return None  # 204 No Content