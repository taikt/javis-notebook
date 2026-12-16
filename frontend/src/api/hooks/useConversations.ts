import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '../client';

export interface Conversation {
  id: string;
  notebook_id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export function useConversations(notebookId: string | undefined) {
  return useQuery({
    queryKey: ['conversations', notebookId],
    queryFn: async () => {
      if (!notebookId) return [];
      const response = await apiClient.get<Conversation[]>(
        `/notebooks/${notebookId}/conversations`
      );
      return response.data;
    },
    enabled: !!notebookId,
    refetchInterval: false,
    refetchOnWindowFocus: false,
    refetchOnMount: false,
    staleTime: Infinity,
  });
}

export function useCreateConversation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: { notebookId: string; title?: string }) => {
      console.log('📤 Sending create conversation request:', data);
      
      const response = await apiClient.post<Conversation>(
        `/notebooks/${data.notebookId}/conversations`,
        { title: data.title || 'New Chat' }  // Ensure the correct format is sent
      );
      
      console.log('📥 Create conversation response:', response.data);
      return response.data;
    },
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ 
        queryKey: ['conversations', variables.notebookId] 
      });
    },
  });
}

export function useDeleteConversation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (conversationId: string) => {
      await apiClient.delete(`/conversations/${conversationId}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['conversations'] });
    },
  });
}