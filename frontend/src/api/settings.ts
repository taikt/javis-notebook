import apiClient from './client';
import type { Settings } from '@/types/api';

export const settingsApi = {
  async getSettings(): Promise<Settings> {
    const { data } = await apiClient.get('/settings');
    return data;
  },

  async updateCopilotToken(token: string): Promise<Settings> {
    const { data } = await apiClient.put('/settings/copilot-token', { copilot_token: token });
    return data;
  },
};