from typing import Optional, List
from uuid import UUID
from sqlalchemy.orm import Session
from loguru import logger

from app.repositories.notebook_repository import NotebookRepository
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.message_repository import MessageRepository
from app.services.rag.rag_service import RAGService
from app.schemas.chat import ChatResponse, ConversationResponse, MessageResponse

class ChatService:
    """Business logic for chat operations"""
    
    def __init__(self, db: Session):
        self.db = db
        self.notebook_repo = NotebookRepository(db)
        self.conversation_repo = ConversationRepository(db)
        self.message_repo = MessageRepository(db)
        self.rag_service = RAGService(db)
    
    async def chat(
        self,
        notebook_id: UUID,
        user_id: UUID,
        question: str,
        conversation_id: Optional[UUID] = None,
        top_k: int = 30
    ) -> Optional[ChatResponse]:
        """Process a chat message"""
        # Verify notebook ownership
        notebook = self.notebook_repo.get_by_id(notebook_id)
        if not notebook or notebook.user_id != user_id:
            return None
        
        # Get or create conversation
        if conversation_id:
            conversation = self.conversation_repo.get_by_id(conversation_id)
            if not conversation or conversation.notebook_id != notebook_id:
                return None
        else:
            conversation = self.conversation_repo.create(
                notebook_id=notebook_id,
                title=question[:100]
            )
        
        # Save user message
        user_message = self.message_repo.create_user_message(
            conversation_id=conversation.id,
            content=question
        )
        
        # Query RAG system
        rag_response = await self.rag_service.query_notebook(
            notebook_id=notebook_id,
            question=question,
            top_k=top_k
        )
        
        # Save assistant message
        assistant_message = self.message_repo.create_assistant_message(
            conversation_id=conversation.id,
            content=rag_response["answer"],
            metadata={
                "sources": rag_response["sources"],
                "citations": [c.dict() for c in rag_response["citations"]]
            }
        )
        
        return ChatResponse(
            answer=rag_response["answer"],
            conversation_id=str(conversation.id),
            message_id=str(assistant_message.id),
            sources=rag_response["sources"],
            citations=rag_response["citations"],
            metadata=assistant_message.metadata
        )
    
    async def get_conversations(self, notebook_id: UUID, user_id: UUID) -> List[ConversationResponse]:
        """Get all conversations for a notebook"""
        notebook = self.notebook_repo.get_by_id(notebook_id)
        if not notebook or notebook.user_id != user_id:
            return []
        
        conversations = self.conversation_repo.get_by_notebook(notebook_id)
        
        result = []
        for conv in conversations:
            messages = self.message_repo.get_by_conversation(conv.id)
            result.append(ConversationResponse(
                id=str(conv.id),
                notebook_id=str(conv.notebook_id),
                title=conv.title,
                created_at=conv.created_at,
                updated_at=conv.updated_at,
                messages=[MessageResponse.from_orm(m) for m in messages]
            ))
        
        return result
    
    async def get_conversation(self, conversation_id: UUID, user_id: UUID) -> Optional[ConversationResponse]:
        """Get a single conversation with messages"""
        conversation = self.conversation_repo.get_with_messages(conversation_id)
        
        if not conversation:
            return None
        
        # Verify ownership
        notebook = self.notebook_repo.get_by_id(conversation.notebook_id)
        if not notebook or notebook.user_id != user_id:
            return None
        
        return ConversationResponse(
            id=str(conversation.id),
            notebook_id=str(conversation.notebook_id),
            title=conversation.title,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
            messages=[MessageResponse.from_orm(m) for m in conversation.messages]
        )
    
    async def clear_conversation_messages(
        self, 
        conversation_id: UUID, 
        user_id: UUID
    ) -> bool:
        """Clear all messages in a conversation"""
        conversation = self.conversation_repo.get_by_id(conversation_id)
        
        if not conversation:
            return False
        
        # Verify ownership
        notebook = self.notebook_repo.get_by_id(conversation.notebook_id)
        if not notebook or notebook.user_id != user_id:
            return False
        
        # Delete all messages
        deleted_count = self.message_repo.delete_by_conversation(conversation_id)
        
        logger.info(f"✅ Deleted {deleted_count} messages from conversation {conversation_id}")
        return True