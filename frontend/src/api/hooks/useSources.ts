import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { sourcesApi } from '../sources';

export function useSources(notebookId: string) {
  return useQuery({
    queryKey: ['sources', notebookId],
    queryFn: () => sourcesApi.list(notebookId),
    enabled: !!notebookId,
  });
}

export function useUploadSource(notebookId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => sourcesApi.upload(notebookId, file),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sources', notebookId] });
    },
  });
}