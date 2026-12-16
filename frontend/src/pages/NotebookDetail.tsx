import { useState, useCallback, useEffect, useRef, useMemo } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useNotebook } from '@/api/hooks/useNotebooks';
import { useSources } from '@/api/hooks/useSources';
import { useConversations } from '@/api/hooks/useConversations';
import { useClearMessages } from '@/api/hooks/useMessages';
import { Trash2 } from 'lucide-react';
import { SourcesSidebar } from '@/components/SourcesSidebar';
import { ChatPage } from './Chat';
import '../styles/NotebookDetail.css';

export function NotebookDetailPage() {
  const { notebookId } = useParams<{ notebookId: string }>();
  const navigate = useNavigate();
  const { data: notebook, isLoading: notebookLoading } = useNotebook(notebookId!);
  const { data: sources, isLoading: sourcesLoading } = useSources(notebookId!);
  const { data: conversations } = useConversations(notebookId!);
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  const [clearChatKey, setClearChatKey] = useState(0);

  // selection state
  const [selectedSourceIds, setSelectedSourceIds] = useState<string[]>([]);
  // when false => search all sources; when true => only use selectedSourceIds
  const [useSelectedOnly, setUseSelectedOnly] = useState(false);

  // track whether we already initialized default selection to avoid overwriting user choice
  const initializedSelection = useRef(false);

  // Get current conversation ID (assume first conversation for now)
  const currentConversationId = conversations?.[0]?.id;

  // ✅ NEW: Use clear messages mutation
  const clearMessagesMutation = useClearMessages(currentConversationId || '');

  // Initialize default: select all sources when sources load (only once)
  useEffect(() => {
    if (initializedSelection.current) return;
    if (!sources || sources.length === 0) return;

    // default behavior: "select all" -> we represent that by setting selectedSourceIds to all ids
    // and useSelectedOnly = false (meaning searches by default will include all sources)
    const allIds = sources.map((s: any) => String(s.id));
    setSelectedSourceIds(allIds);
    setUseSelectedOnly(false);
    initializedSelection.current = true;
  }, [sources]);

  // Callback from SourcesSidebar when user changes selection / toggles "use selected only"
  const handleSelectionChange = useCallback((sourceIds: string[], useSelectedOnlyFlag: boolean) => {
    if (import.meta.env.DEV) {
      console.debug('[NotebookDetail] Selection changed:', { sourceIds, useSelectedOnlyFlag });
    }
    // mark that user explicitly interacted
    initializedSelection.current = true;
    setSelectedSourceIds(sourceIds);
    setUseSelectedOnly(useSelectedOnlyFlag);
  }, []);

  // IMPROVED: Clear chat messages by calling API
  const handleClearChat = async () => {
    if (!currentConversationId) {
      alert('No conversation to clear');
      return;
    }

    if (!confirm('Clear all chat messages? This will delete the conversation history but keep your sources.')) {
      return;
    }

    console.log('🗑️ Clearing chat for conversation:', currentConversationId);

    try {
      // Call API to delete messages
      await clearMessagesMutation.mutateAsync();

      // Force ChatPage to remount (optional, query invalidation should handle it)
      setClearChatKey(prev => prev + 1);

      console.log('✅ Chat cleared successfully');
    } catch (error) {
      console.error('❌ Failed to clear chat:', error);
      alert('Failed to clear chat. Please try again.');
    }
  };

  // compute number of sources currently "used" for search/chat UI
  const selectedCount = useMemo(() => {
    if (!sources) return 0;
    return useSelectedOnly ? selectedSourceIds.length : sources.length;
  }, [useSelectedOnly, selectedSourceIds, sources]);

  if (notebookLoading || sourcesLoading) {
    return (
      <div className="notebook-detail-loading">
        <div className="loading-spinner" />
        <p>Loading notebook...</p>
      </div>
    );
  }

  if (!notebook) {
    return (
      <div className="notebook-detail-loading">
        <p style={{ color: '#ef4444', marginBottom: '16px' }}>Notebook not found</p>
        <button
          onClick={() => navigate('/notebooks')}
          style={{
            padding: '10px 20px',
            background: '#3b82f6',
            color: 'white',
            border: 'none',
            borderRadius: '8px',
            cursor: 'pointer'
          }}
        >
          ← Back to Notebooks
        </button>
      </div>
    );
  }

  return (
    <div className="notebook-detail-page">
      {/* ✅ FIXED SECTION HEADERS */}
      <div className="notebook-sections-header">
        {isSidebarOpen && (
          <div className="section-header sources-section">
            <h2>Sources</h2>
            <button
              className="toggle-button"
              onClick={() => setIsSidebarOpen(false)}
              title="Hide sources"
            >
              ✕
            </button>
          </div>
        )}
        <div className={`section-header chat-section ${!isSidebarOpen ? 'full-width' : ''}`}>
          <div className="chat-section-left">
            {!isSidebarOpen && (
              <button
                className="toggle-button"
                onClick={() => setIsSidebarOpen(true)}
                title="Show sources"
              >
                ☰
              </button>
            )}
            <h2>Chat</h2>
            {/* show current source count like NotebookLM */}
            <div style={{ marginLeft: 12, fontSize: 13, color: '#6b7280' }}>
              {selectedCount === 0
                ? 'No sources selected'
                : (useSelectedOnly
                    ? `Using ${selectedCount} source${selectedCount !== 1 ? 's' : ''}`
                    : `Searching all ${selectedCount} sources`)
              }
            </div>
          </div>
          {/* ✅ CLEAR CHAT BUTTON */}
          <button
            className="clear-chat-button"
            onClick={handleClearChat}
            title="Clear chat messages"
            disabled={!currentConversationId || clearMessagesMutation.isPending}
          >
            <Trash2 className="w-4 h-4" />
            {clearMessagesMutation.isPending ? 'Clearing...' : 'Clear chat'}
          </button>
        </div>
      </div>

      {/* ✅ SCROLLABLE CONTENT */}
      <div className="notebook-sections-content">
        {isSidebarOpen && (
          <div className="sources-content-wrapper">
            <SourcesSidebar
              notebookId={notebookId!}
              onSelectionChange={handleSelectionChange}
            />
          </div>
        )}

        <div className={`chat-content-wrapper ${!isSidebarOpen ? 'full-width' : ''}`}>
          <ChatPage
            key={clearChatKey}
            // ChatPage should read these props and send correct sources to backend:
            selectedSourceIds={selectedSourceIds}
            useSelectedOnly={useSelectedOnly}
          />
        </div>
      </div>
    </div>
  );
}