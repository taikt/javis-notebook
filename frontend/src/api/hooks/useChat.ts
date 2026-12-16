import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { chatApi } from '../chat';
import type { ChatRequest } from '@/types/api';

export function useConversations(notebookId: string) {
  return useQuery({
    queryKey: ['conversations', notebookId],
    queryFn: () => chatApi.listConversations(notebookId),
    enabled: !!notebookId,
  });
}

export function useConversation(conversationId: string) {
  return useQuery({
    queryKey: ['conversations', conversationId],
    queryFn: () => chatApi.getConversation(conversationId),
    enabled: !!conversationId,
  });
}

export function useSendMessage(notebookId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: ChatRequest) => chatApi.sendMessage(notebookId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['conversations', notebookId] });
    },
  });
}