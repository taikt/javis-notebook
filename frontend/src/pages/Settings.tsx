import { useState, useEffect } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { settingsApi } from '@/api/settings';

export function SettingsPage() {
  const queryClient = useQueryClient();
  const { data: settings } = useQuery({
    queryKey: ['settings'],
    queryFn: settingsApi.getSettings,
  });
  const updateToken = useMutation({
    mutationFn: settingsApi.updateCopilotToken,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['settings'] });
      alert('Copilot token updated!');
    },
  });

  const [token, setToken] = useState('');

  useEffect(() => {
    if (settings?.copilot_token) {
      setToken(settings.copilot_token);
    }
  }, [settings]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await updateToken.mutateAsync(token);
    } catch (error) {
      console.error('Failed to update token', error);
      alert('Failed to update token.');
    }
  };

  return (
    <div style={{ padding: '20px', maxWidth: '600px', margin: '0 auto' }}>
      <h1>Settings</h1>
      <form onSubmit={handleSave} style={{ marginTop: '20px' }}>
        <label>
          <strong>Copilot Token:</strong>
          <input
            type="password"
            value={token}
            onChange={(e) => setToken(e.target.value)}
            placeholder="Enter your Copilot token"
            style={{ width: '100%', padding: '8px', marginTop: '5px' }}
          />
        </label>
        <button type="submit" style={{ marginTop: '10px' }} disabled={updateToken.isPending}>
          {updateToken.isPending ? 'Saving...' : 'Save'}
        </button>
      </form>
    </div>
  );
}