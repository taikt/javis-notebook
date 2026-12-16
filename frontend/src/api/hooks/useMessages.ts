import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '../client';

export interface Message {
  id: string;
  conversation_id: string;
  role: 'user' | 'assistant';
  content: string;
  sources?: Array<{ fileName: string; score: number }>;
  created_at: string;
}

export function useMessages(conversationId: string) {
  return useQuery({
    queryKey: ['messages', conversationId],
    queryFn: async () => {
      if (!conversationId) return [];
      
      console.log('📋 Fetching messages for conversation:', conversationId);
      
      const response = await apiClient.get<Message[]>(
        `/conversations/${conversationId}/messages`
      );
      
      console.log('✅ Messages fetched:', response.data.length);
      return response.data;
    },
    enabled: !!conversationId,
    refetchInterval: false,
    refetchOnWindowFocus: false,
    staleTime: 0, // Cache for 5 seconds
  });
}

export function useSendMessage(conversationId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (content: string) => {
      if (!conversationId) {
        throw new Error('No conversation ID');
      }

      console.log('📤 Sending message:', { conversationId, content: content.substring(0, 50) + '...' });

      const response = await apiClient.post<Message>(
        `/conversations/${conversationId}/messages`,
        { content }
      );

      console.log('✅ Message sent successfully:', response.data.id);
      return response.data;
    },
    onSuccess: () => {
      console.log('🔄 Invalidating messages query to refetch...');
      
      // ✅ Invalidate messages to refetch
      queryClient.invalidateQueries({ 
        queryKey: ['messages', conversationId] 
      });
      
      console.log('✅ Messages query invalidated');
    },
    onError: (error) => {
      console.error('❌ Failed to send message:', error);
    },
  });
}

export function useClearMessages(conversationId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async () => {
      if (!conversationId) {
        throw new Error('No conversation ID');
      }

      console.log('🗑️ Clearing messages for conversation:', conversationId);

      const { chatApi } = await import('../chat');
      await chatApi.clearConversationMessages(conversationId);

      console.log('✅ Messages cleared successfully');
    },
    onSuccess: () => {
      console.log('🔄 Invalidating messages query...');
      
      // Invalidate messages query to trigger refetch
      queryClient.invalidateQueries({ 
        queryKey: ['messages', conversationId] 
      });
      
      console.log('✅ Messages query invalidated');
    },
    onError: (error) => {
      console.error('❌ Failed to clear messages:', error);
    },
  });
}