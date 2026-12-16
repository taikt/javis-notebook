import apiClient from './client';
import type { Source } from '@/types/api';

export interface AddFromPathRequest {
  path: string;
  recursive: boolean;
}

export interface AddFromPathResponse {
  total_files: number;
  added: string[];
  failed: Array<{ file_path: string; error: string }>;
}

export const sourcesApi = {
  async upload(notebookId: string, file: File): Promise<Source> {
    const formData = new FormData();
    formData.append('file', file);
    const { data } = await apiClient.post(`/notebooks/${notebookId}/sources`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return data;
  },

  async addFromPath(
    notebookId: string,
    path: string,
    recursive: boolean = true
  ): Promise<AddFromPathResponse> {
    const { data } = await apiClient.post(
      `/notebooks/${notebookId}/sources/from-path`,
      { path, recursive }
    );
    return data;
  },

  async list(notebookId: string): Promise<Source[]> {
    const { data } = await apiClient.get(`/notebooks/${notebookId}/sources`);
    return data;
  },

  async delete(sourceId: string): Promise<void> {
    await apiClient.delete(`/sources/${sourceId}`);
  },
};