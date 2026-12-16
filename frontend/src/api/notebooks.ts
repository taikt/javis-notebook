import apiClient from './client';
import type { Notebook } from '@/types/api';

export const notebooksApi = {
  async list(): Promise<Notebook[]> {
    const { data } = await apiClient.get('/notebooks');
    return data;
  },

  async get(id: string): Promise<Notebook> {
    const { data } = await apiClient.get(`/notebooks/${id}`);
    return data;
  },

  async create(payload: { title: string; description?: string; emoji?: string }): Promise<Notebook> {
    const { data } = await apiClient.post('/notebooks', payload);
    return data;
  },

  async update(id: string, payload: Partial<Notebook>): Promise<Notebook> {
    const { data } = await apiClient.put(`/notebooks/${id}`, payload);
    return data;
  },

  async delete(id: string): Promise<void> {
    await apiClient.delete(`/notebooks/${id}`);
  },
};