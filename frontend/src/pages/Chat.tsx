import { useState, useEffect, useRef, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useNotebook } from '@/api/hooks/useNotebooks';
import { useSources } from '@/api/hooks/useSources';
import { useConversations, useCreateConversation } from '@/api/hooks/useConversations';
import { useMessages } from '@/api/hooks/useMessages';
import { chatApi } from '../api/chat';
import type { MessageResponse } from '../api/chat';
import { ChatMessage } from '@/components/ChatMessage';
import '../styles/ChatPage.css';

console.log('🔧 [MODULE] Chat.tsx loaded - ENV MODE:', import.meta.env.MODE);

// ✅ NEW: Props interface
interface ChatPageProps {
  selectedSourceIds?: string[];
  useSelectedOnly?: boolean;
}

// ✅ FIXED: Accept props from NotebookDetail
export function ChatPage({ 
  selectedSourceIds = [], 
  useSelectedOnly = false 
}: ChatPageProps) {
  const { notebookId, conversationId } = useParams<{ notebookId: string; conversationId?: string }>();
  const navigate = useNavigate();
  
  const { data: notebook, isLoading: notebookLoading } = useNotebook(notebookId!);
  const { data: sources, isLoading: sourcesLoading } = useSources(notebookId!);
  const { data: conversations, isLoading: conversationsLoading } = useConversations(notebookId!);
  const { data: messages, isLoading: messagesLoading, refetch: refetchMessages } = useMessages(conversationId || '');
  
  const createConversation = useCreateConversation();
  
  const [input, setInput] = useState('');
  const [localMessages, setLocalMessages] = useState<MessageResponse[]>([]);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const isCreatingRef = useRef(false);
  const pollingIntervalsRef = useRef<Map<string, ReturnType<typeof setInterval>>>(new Map());

  // ✅ REMOVED: getSourceSelection() - no longer needed, use props instead

  // Sync local messages with fetched messages
  useEffect(() => {
    if (messages) {
      setLocalMessages(messages as MessageResponse[]);
    }
  }, [messages]);

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [localMessages]);

  // Poll message status for "processing" messages
  useEffect(() => {
    const processingMessages = localMessages.filter(m => 
      m.status === 'processing' && 
      !m.id.startsWith('temp-')
    );
    
    processingMessages.forEach(msg => {
      if (pollingIntervalsRef.current.has(msg.id)) return;
      
      console.log(`🔄 [POLL] Starting poll for message ${msg.id}`);
      
      const intervalId = setInterval(async () => {
        try {
          const updatedMessage = await chatApi.getMessageStatus(msg.id);
          
          console.log(`📊 [POLL] Result for ${msg.id}:`, updatedMessage.status);
          
          setLocalMessages(prev => prev.map(m => 
            m.id === msg.id ? updatedMessage : m
          ));
          
          if (updatedMessage.status === 'completed' || updatedMessage.status === 'error') {
            console.log(`✅ [POLL] Message ${msg.id} finished (${updatedMessage.status}), stopping poll`);
            const interval = pollingIntervalsRef.current.get(msg.id);
            if (interval) {
              clearInterval(interval);
              pollingIntervalsRef.current.delete(msg.id);
            }
            refetchMessages();
          }
        } catch (error) {
          console.error(`❌ [POLL] Failed to poll message ${msg.id}:`, error);
        }
      }, 2000);
      
      pollingIntervalsRef.current.set(msg.id, intervalId);
    });
    
    return () => {
      pollingIntervalsRef.current.forEach(interval => clearInterval(interval));
      pollingIntervalsRef.current.clear();
    };
  }, [localMessages, refetchMessages]);

  // Auto-create conversation if needed
  useEffect(() => {
    if (conversationId) {
      isCreatingRef.current = false;
      return;
    }

    if (isCreatingRef.current) return;
    if (notebookLoading || sourcesLoading || conversationsLoading) return;
    if (!notebook || !Array.isArray(sources) || sources.length === 0) return;

    (async () => {
      try {
        if (conversations && conversations.length > 0) {
          const latestConv = conversations[0];
          console.log('📌 [INIT] Redirecting to existing conversation:', latestConv.id);
          window.location.href = `/notebooks/${notebookId}/chat/${latestConv.id}`;
          return;
        }

        isCreatingRef.current = true;
        console.log('🆕 [INIT] Creating new conversation...');
        
        const conv = await createConversation.mutateAsync({ 
          notebookId: notebookId!, 
          title: 'New Chat' 
        });
        
        console.log('✅ [INIT] Conversation created:', conv.id);
        window.location.href = `/notebooks/${notebookId}/chat/${conv.id}`;
        
      } catch (error) {
        console.error('❌ [INIT] createConversation failed:', error);
        isCreatingRef.current = false;
        alert('Failed to create conversation. Please refresh and try again.');
      }
    })();
  }, [
    conversationId,
    notebook?.id,
    notebookLoading,
    sources?.length,
    sourcesLoading,
    conversations?.length,
    conversationsLoading,
    notebookId,
    createConversation,
  ]);

  // ✅ IMPROVED: Use props for source filtering
  const handleSend = useCallback(async () => {
    if (!input.trim() || !conversationId) return;

    const userMessageText = input.trim();
    setInput('');
    
    // ✅ Step 1: Determine source_ids to send
    const sourceIdsToSend = useSelectedOnly && selectedSourceIds.length > 0 
      ? selectedSourceIds 
      : undefined;
    
    console.log('📤 [SEND] Preparing to send message:', {
      conversationId,
      messageLength: userMessageText.length,
      useSelectedOnly,
      selectedSourceIds: selectedSourceIds.length,
      sourceIdsToSend: sourceIdsToSend?.length || 'ALL',
      willFilterSources: sourceIdsToSend !== undefined
    });
    
    const tempUserId = `temp-user-${Date.now()}`;
    const tempAssistantId = `temp-assistant-${Date.now()}`;
    
    const optimisticUserMsg: MessageResponse = {
      id: tempUserId,
      conversation_id: conversationId,
      role: 'user',
      content: userMessageText,
      status: 'completed',
      created_at: new Date().toISOString(),
    };

    const optimisticAssistantMsg: MessageResponse = {
      id: tempAssistantId,
      conversation_id: conversationId,
      role: 'assistant',
      content: '',
      status: 'processing',
      created_at: new Date().toISOString(),
    };

    setLocalMessages(prev => [...prev, optimisticUserMsg, optimisticAssistantMsg]);

    try {
      console.log('📤 [SEND] Calling API with source filtering...');
      const startTime = Date.now();
      
      // ✅ FIXED: Pass sourceIdsToSend to API
      const response = await chatApi.sendMessageAsync(
        conversationId, 
        userMessageText,
        sourceIdsToSend  // ✅ undefined = all sources, string[] = filtered sources
      );
      
      const duration = Date.now() - startTime;
      console.log(`✅ [SEND] Response received in ${duration}ms:`, {
        userMessageId: response.user_message.id,
        assistantMessageId: response.assistant_message.id,
        assistantStatus: response.assistant_message.status,
        usedSourceFilter: response.assistant_message.metadata?.used_source_filter,
        selectedSourceCount: response.assistant_message.metadata?.selected_source_ids?.length
      });
      
      setLocalMessages(prev => {
        const filtered = prev.filter(
          m => m.id !== tempUserId && m.id !== tempAssistantId
        );
        return [
          ...filtered,
          response.user_message,
          response.assistant_message
        ];
      });
      
    } catch (error) {
      console.error('❌ [SEND] Failed to send message:', error);
      
      setLocalMessages(prev => 
        prev.filter(m => m.id !== tempUserId && m.id !== tempAssistantId)
      );
      
      alert('Failed to send message. Please try again.');
      setInput(userMessageText);
    }
  }, [input, conversationId, selectedSourceIds, useSelectedOnly]);

  const handleKeyPress = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  if (notebookLoading || sourcesLoading || conversationsLoading) {
    return (
      <div className="chat-loading">
        <div className="loading-spinner" />
        <p className="loading-text">Loading notebook...</p>
      </div>
    );
  }

  if (!notebook || !sources || sources.length === 0) {
    return (
      <div className="chat-no-sources">
        <p className="no-sources-message">
          📚 No sources available. Upload documents to start chatting.
        </p>
        <button 
          onClick={() => navigate(`/notebooks/${notebookId}`)}
          className="back-to-notebook-button"
        >
          ← Back to Notebook
        </button>
      </div>
    );
  }

  if (!conversationId && isCreatingRef.current) {
    return (
      <div className="chat-loading">
        <div className="loading-spinner" />
        <p className="loading-text">Creating conversation...</p>
      </div>
    );
  }

  return (
    <div className="chat-page">
      <div className="chat-messages">
        {messagesLoading && localMessages.length === 0 ? (
          <div className="chat-empty-state">
            <div className="loading-spinner" />
            <p className="loading-text">Loading messages...</p>
          </div>
        ) : localMessages.length > 0 ? (
          <>
            {localMessages.map((msg) => (
              <ChatMessage key={msg.id} message={msg} />
            ))}
            <div ref={messagesEndRef} />
          </>
        ) : (
          <div className="chat-empty-state">
            <div className="empty-icon">💬</div>
            <p className="empty-message">No messages yet. Start a conversation!</p>
          </div>
        )}
      </div>

      <div className="chat-input-container">
        <div className="chat-input-wrapper">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder={conversationId ? "Ask a question about your documents..." : "Creating conversation..."}
            disabled={!conversationId}
            className="chat-input"
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || !conversationId}
            className="chat-send-button"
          >
            📤 Send
          </button>
        </div>
        
        {!conversationId && (
          <p className="chat-input-warning">
            ⚠️ Waiting for conversation to be created...
          </p>
        )}
        
      </div>
    </div>
  );
}
