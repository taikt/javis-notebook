import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { notebooksApi } from '../notebooks';

export function useNotebooks() {
  return useQuery({
    queryKey: ['notebooks'],
    queryFn: notebooksApi.list,
  });
}

export function useNotebook(id: string) {
  return useQuery({
    queryKey: ['notebooks', id],
    queryFn: () => notebooksApi.get(id),
    enabled: !!id,
  });
}

export function useCreateNotebook() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: notebooksApi.create,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notebooks'] });
    },
  });
}

export function useDeleteNotebook() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: notebooksApi.delete,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notebooks'] });
    },
  });
}