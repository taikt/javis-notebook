import apiClient from './client';
import type { ChatRequest, ChatResponse, Conversation } from '@/types/api';

console.log('🔧 [DEBUG] chat.ts is loading...');

// ==================== EXPORTED TYPES ====================

export interface MessageResponse {
  id: string;
  conversation_id: string;
  role: 'user' | 'assistant';
  content: string;
  status: 'pending' | 'processing' | 'completed' | 'error';
  error?: string;
  metadata?: {
    sources?: string[];
    citations?: Array<{
      source_id: string;
      chunk_text: string;
    }>;
    used_source_filter?: boolean;
    selected_source_ids?: string[];
  };
  created_at: string;
  updated_at?: string;
}

export interface AsyncMessageResponse {
  user_message: MessageResponse;
  assistant_message: MessageResponse;
}

console.log('✅ [DEBUG] chat.ts types exported successfully');

// ==================== API METHODS ====================

export const chatApi = {
  /**
   * Send async message with optional source filtering
   * @param conversationId - Conversation UUID
   * @param content - User message text
   * @param sourceIds - Optional array of source IDs to query (if undefined, queries all sources)
   */
  async sendMessageAsync(
    conversationId: string, 
    content: string,
    sourceIds?: string[]  // ✅ NEW PARAMETER
  ): Promise<AsyncMessageResponse> {
    console.log('📤 [API] Sending async message to conversation:', conversationId);
    console.log('   📝 Content length:', content.length);
    
    // ✅ IMPROVED: Build request body conditionally
    const requestBody: { content: string; source_ids?: string[] } = { content };

    // ✅ NEW: Detailed logging for source selection
    if (sourceIds && sourceIds.length > 0) {
      console.log(`   🎯 With source filter: ${sourceIds.length} sources`);
      console.log(`   📋 Source IDs:`, sourceIds);
    } else {
      console.log('   🌐 Querying all sources');
    }
    
  
    if (sourceIds && sourceIds.length > 0) {
      requestBody.source_ids = sourceIds;
    }
    
    console.log('📤 [API] Request body:', JSON.stringify(requestBody, null, 2));
    // ✅ Log FULL request body before sending
    console.log('📤 [API] Full request body:', JSON.stringify(requestBody, null, 2));
    
    try {
      const { data } = await apiClient.post<AsyncMessageResponse>(
        `/conversations/${conversationId}/messages/async`,
        requestBody  // ✅ Send with source_ids
      );
      
      console.log('✅ [API] Async message response received:', {
        userMessageId: data.user_message.id,
        assistantMessageId: data.assistant_message.id,
        assistantStatus: data.assistant_message.status
      });
      
      return data;
    } catch (error) {
      console.error('❌ [API] Failed to send message:', error);
      throw error;
    }
  },

  /**
   * Poll message status
   * @param messageId - Message UUID
   */
  async getMessageStatus(messageId: string): Promise<MessageResponse> {
    try {
      const { data } = await apiClient.get<MessageResponse>(`/messages/${messageId}/status`);
      return data;
    } catch (error) {
      console.error(`❌ [API] Failed to get message status for ${messageId}:`, error);
      throw error;
    }
  },

  /**
   * Get all messages in conversation
   * @param conversationId - Conversation UUID
   */
  async getMessages(conversationId: string): Promise<MessageResponse[]> {
    try {
      const { data } = await apiClient.get<MessageResponse[]>(`/conversations/${conversationId}/messages`);
      console.log(`✅ [API] Fetched ${data.length} messages for conversation ${conversationId}`);
      return data;
    } catch (error) {
      console.error(`❌ [API] Failed to get messages for conversation ${conversationId}:`, error);
      throw error;
    }
  },

  /**
   * List conversations in notebook
   * @param notebookId - Notebook UUID
   */
  async listConversations(notebookId: string): Promise<Conversation[]> {
    try {
      const { data } = await apiClient.get(`/notebooks/${notebookId}/conversations`);
      console.log(`✅ [API] Fetched ${data.length} conversations for notebook ${notebookId}`);
      return data;
    } catch (error) {
      console.error(`❌ [API] Failed to list conversations for notebook ${notebookId}:`, error);
      throw error;
    }
  },

  /**
   * Get single conversation
   * @param conversationId - Conversation UUID
   */
  async getConversation(conversationId: string): Promise<Conversation> {
    try {
      const { data } = await apiClient.get(`/conversations/${conversationId}`);
      console.log(`✅ [API] Fetched conversation ${conversationId}`);
      return data;
    } catch (error) {
      console.error(`❌ [API] Failed to get conversation ${conversationId}:`, error);
      throw error;
    }
  },

  /**
   * Legacy: synchronous message (deprecated, use sendMessageAsync)
   * @param notebookId - Notebook UUID
   * @param payload - Chat request payload
   */
  async sendMessage(notebookId: string, payload: ChatRequest): Promise<ChatResponse> {
    console.warn('⚠️ [API] Using deprecated sendMessage. Consider using sendMessageAsync instead.');
    try {
      const { data } = await apiClient.post(`/notebooks/${notebookId}/chat`, payload);
      return data;
    } catch (error) {
      console.error(`❌ [API] Failed to send message to notebook ${notebookId}:`, error);
      throw error;
    }
  },

  /**
   * Clear all messages in a conversation
   * @param conversationId - Conversation UUID
   */
  async clearConversationMessages(conversationId: string): Promise<void> {
    console.log('🗑️ [API] Clearing messages for conversation:', conversationId);
    
    try {
      await apiClient.delete(`/conversations/${conversationId}/messages`);
      console.log('✅ [API] Messages cleared successfully');
    } catch (error) {
      console.error(`❌ [API] Failed to clear messages for conversation ${conversationId}:`, error);
      throw error;
    }
  },
  
};

console.log('✅ [DEBUG] chat.ts loaded successfully');