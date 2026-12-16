import { useState, useEffect, useRef } from 'react';
import { useSources, useUploadSource } from '@/api/hooks/useSources';
import { sourcesApi } from '@/api/sources';
import { useQueryClient } from '@tanstack/react-query';
import '../styles/SourcesSidebar.css';
import { AddFromPathDialog } from './AddFromPathDialog';

interface SourcesSidebarProps {
  notebookId: string;
  onSelectionChange?: (sourceIds: string[], useSelectedOnly: boolean) => void;
}

export function SourcesSidebar({ notebookId, onSelectionChange }: SourcesSidebarProps) {
  const queryClient = useQueryClient();
  const { data: sources = [], isLoading } = useSources(notebookId);
  const uploadSource = useUploadSource(notebookId);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedSources, setSelectedSources] = useState<Set<string>>(new Set());
  // useSelectedOnly = true => search only in selectedSources
  // useSelectedOnly = false => search all sources (default)
  const [useSelectedOnly, setUseSelectedOnly] = useState(false);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [showAddFromPathDialog, setShowAddFromPathDialog] = useState(false);

  const [uploadProgress, setUploadProgress] = useState({
    total: 0,
    completed: 0,
    failed: 0,
    uploading: false
  });

  const initializedRef = useRef(false);

  // Initialize once when sources load: default = search ALL => selectedSources = all ids, useSelectedOnly = false
  useEffect(() => {
    if (initializedRef.current) return;
    if (!sources || sources.length === 0) return;

    const savedSelectionRaw = localStorage.getItem(`selected-sources-${notebookId}`);
    const savedToggleRaw = localStorage.getItem(`use-selected-only-${notebookId}`);

    try {
      const parsed = savedSelectionRaw ? (JSON.parse(savedSelectionRaw) as string[]) : null;
      const toggleValue = savedToggleRaw === 'true';

      // If saved selection exists and meaningful (non-empty) or toggle explicitly saved, restore it.
      if ((Array.isArray(parsed) && parsed.length > 0) || savedToggleRaw !== null) {
        if (Array.isArray(parsed) && parsed.length > 0) {
          setSelectedSources(new Set(parsed));
        } else {
          // parsed empty but toggle saved -> fallback to all when toggle=false
          if (!toggleValue) {
            setSelectedSources(new Set(sources.map(s => String(s.id))));
          } else {
            setSelectedSources(new Set());
          }
        }
        setUseSelectedOnly(toggleValue);
        console.log('[SourcesSidebar] Initialized from localStorage', { parsed, toggleValue });
      } else {
        // default: select all and search all
        setSelectedSources(new Set(sources.map(s => String(s.id))));
        setUseSelectedOnly(false);
        console.log('[SourcesSidebar] Default init: selected all, search all');
      }
    } catch (e) {
      // fallback
      setSelectedSources(new Set(sources.map(s => String(s.id))));
      setUseSelectedOnly(false);
      console.error('[SourcesSidebar] init parse error, fallback to select all', e);
    }

    initializedRef.current = true;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sources, notebookId]);

  // Persist + notify parent, but only after initialization to avoid overwriting saved with intermediate states
  useEffect(() => {
    if (!initializedRef.current) return;
    const arr = Array.from(selectedSources);
    localStorage.setItem(`selected-sources-${notebookId}`, JSON.stringify(arr));
    localStorage.setItem(`use-selected-only-${notebookId}`, String(useSelectedOnly));
    onSelectionChange?.(arr, useSelectedOnly);
  }, [selectedSources, useSelectedOnly, notebookId, onSelectionChange]);

  const handleUpload = () => {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = '.pdf,.docx,.docm,.txt,.md,.py,.java,.cpp,.h,.js,.ts,.tsx,.jsx,.json,.csv,.xlsx,.xlsm,.pptx,.pptm';
    input.multiple = true;

    input.onchange = async (e: Event) => {
      const target = e.target as HTMLInputElement;
      const files = Array.from(target.files || []) as File[];
      if (files.length === 0) return;

      setUploadProgress({ total: files.length, completed: 0, failed: 0, uploading: true });

      const results = await Promise.all(
        files.map(async (file) => {
          try {
            await uploadSource.mutateAsync(file);
            setUploadProgress(prev => ({ ...prev, completed: prev.completed + 1 }));
            return { file: file.name, success: true };
          } catch (err) {
            setUploadProgress(prev => ({ ...prev, completed: prev.completed + 1, failed: prev.failed + 1 }));
            return { file: file.name, success: false, error: err };
          }
        })
      );

      setUploadProgress(prev => ({ ...prev, uploading: false }));
      queryClient.invalidateQueries({ queryKey: ['sources', notebookId] });

      const failed = results.filter(r => !r.success);
      if (failed.length > 0) {
        alert(`Upload finished with ${failed.length} failed files`);
      }
    };

    input.click();
  };

  const handleDelete = async (sourceId: string) => {
    if (!confirm('Delete this source?')) return;
    setDeletingId(sourceId);
    try {
      await sourcesApi.delete(sourceId);
      setSelectedSources(prev => {
        const next = new Set(prev);
        next.delete(sourceId);
        return next;
      });
      queryClient.invalidateQueries({ queryKey: ['sources', notebookId] });
    } catch {
      alert('Failed to delete source');
    } finally {
      setDeletingId(null);
    }
  };

  // Toggle a single source checkbox.
  // After update: if selected count === total => set useSelectedOnly = false (search all)
  // else => set useSelectedOnly = true (search selected)
  const toggleSource = (sourceId: string) => {
    setSelectedSources(prev => {
      const next = new Set(prev);
      if (next.has(sourceId)) next.delete(sourceId);
      else next.add(sourceId);

      // update search mode based on whether all are selected
      if (next.size === (sources?.length || 0)) {
        setUseSelectedOnly(false);
      } else {
        setUseSelectedOnly(true);
      }
      return next;
    });
  };

  // "Search all" checkbox handler. When toggled on -> select all and useSelectedOnly=false.
  // When toggled off -> switch to useSelectedOnly=true but keep current selectedSources (if empty, leave empty so user can pick).
  const handleSearchAllToggle = (checked: boolean) => {
    if (checked) {
      // turn ON search all: ensure all ids selected and mode = search all
      setSelectedSources(new Set((sources || []).map(s => String(s.id))));
      setUseSelectedOnly(false);
    } else {
      // turn OFF search all -> keep current selection but switch to useSelectedOnly
      setUseSelectedOnly(true);
      // do not modify selectedSources here
    }
  };

  const filteredSources = (sources || []).filter(s =>
    s.file_name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const indexedSources = (sources || []).filter(s => 
    s?.status === 'completed' || (s?.status as string) === 'indexed'
  );

  const selectedIndexedCount = Array.from(selectedSources).filter(id =>
    indexedSources.some(s => String(s.id) === id)
  ).length;

  return (
    <div className="sources-sidebar-container">
      <button
        onClick={handleUpload}
        className="add-source-btn-top"
        disabled={uploadSource.isPending || uploadProgress.uploading}
      >
        {uploadProgress.uploading
          ? `⏳ Uploading ${uploadProgress.completed}/${uploadProgress.total}...`
          : uploadSource.isPending
            ? '⏳ Uploading...'
            : '➕ Upload Files'}
      </button>

      <button
        onClick={() => setShowAddFromPathDialog(true)}
        className="add-source-btn-top"
        disabled={uploadProgress.uploading}
        style={{ 
          marginTop: '8px', 
          backgroundColor: '#10b981', 
          borderColor: '#10b981' 
        }}
      >
        📂 Add from Path
      </button>

      {uploadProgress.uploading && (
        <div className="upload-progress-container">
          <div className="upload-progress-bar">
            <div
              className="upload-progress-fill"
              style={{ width: `${(uploadProgress.completed / uploadProgress.total) * 100}%` }}
            />
          </div>
          <p className="upload-progress-text">
            Uploading {uploadProgress.completed}/{uploadProgress.total}
            {uploadProgress.failed > 0 && ` (${uploadProgress.failed} failed)`}
          </p>
        </div>
      )}

      <div className="sources-search">
        <input
          type="text"
          placeholder="Search sources..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="search-input"
        />
      </div>

      {/* Search-all toggle (default checked) */}
      <div className="query-mode-container">
        <label className="query-mode-label">
          <input
            type="checkbox"
            checked={!useSelectedOnly}
            onChange={(e) => handleSearchAllToggle(e.target.checked)}
          />
          <span className="query-mode-text">
            {!useSelectedOnly ? (
              <>
                <span className="query-mode-icon">🌐</span>
                <span>Search all {indexedSources.length} sources</span>
              </>
            ) : (
              <>
                <span className="query-mode-icon">🎯</span>
                <span>Search in {selectedIndexedCount} selected source{selectedIndexedCount !== 1 ? 's' : ''}</span>
              </>
            )}
          </span>
        </label>

        {useSelectedOnly && selectedIndexedCount === 0 && (
          <p className="query-mode-warning">⚠️ No indexed sources selected. Please select at least one.</p>
        )}
      </div>

      {/* Sources list (default: all checked) */}
      <div className="sources-list">
        {isLoading ? (
          <div className="sources-loading">
            <div className="spinner" />
            <p>Loading sources...</p>
          </div>
        ) : filteredSources.length === 0 ? (
          <div className="sources-empty">
            <p>No sources found</p>
            <button onClick={handleUpload} className="add-source-btn-empty">➕ Add your first source</button>
          </div>
        ) : (
          filteredSources.map(source => {
            const id = String(source.id);
            const checked = selectedSources.has(id);
            return (
              <div
                key={id}
                className={`source-item ${checked ? 'selected' : ''}`}
                onClick={() => toggleSource(id)}
              >
                <input
                  type="checkbox"
                  checked={checked}
                  onChange={() => toggleSource(id)}
                  onClick={(e) => e.stopPropagation()}
                />
                <div className="source-icon">📄</div>
                <div className="source-info">
                  <div className="source-name">{source.file_name}</div>
                  <div className={`source-status ${source.status ?? 'unknown'}`}>
                    {source?.status === 'processing' && '⏳ Processing...'}
                    {(source?.status === 'completed' || (source?.status as string) === 'indexed') && `✅ ${source?.chunk_count ?? 0} chunks`}
                    {source?.status === 'failed' && '❌ Failed'}
                    {source?.status === 'pending' && '⏸️ Pending'}
                    {!source?.status && '❓ Unknown'}
                  </div>
                </div>
                <button
                  className="delete-btn"
                  onClick={(e) => { e.stopPropagation(); handleDelete(source.id); }}
                  disabled={deletingId === source.id}
                  title="Delete source"
                >
                  {deletingId === source.id ? '⏳' : '🗑️'}
                </button>
              </div>
            );
          })
        )}
      </div>

      {/* AddFromPath Dialog */}
      <AddFromPathDialog
        notebookId={notebookId}
        isOpen={showAddFromPathDialog}
        onClose={() => setShowAddFromPathDialog(false)}
        onSuccess={() => {
          queryClient.invalidateQueries({ queryKey: ['sources', notebookId] });
        }}
      />
    </div>
  );
}