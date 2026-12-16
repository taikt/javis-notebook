import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useNotebooks, useCreateNotebook, useDeleteNotebook } from '../api/hooks/useNotebooks';
import type { Notebook } from '../types/api';
import '../styles/NotebooksList.css';

const emojiPool = ['📓', '📕', '📗', '📘', '📙', '📝', '📒', '📔', '📖', '🔖', '🧾', '✏️'];

const pickRandomEmoji = () => {
  return emojiPool[Math.floor(Math.random() * emojiPool.length)];
};

const emojiForId = (id: string) => {
  let h = 0;
  for (let i = 0; i < id.length; i++) {
    h = (h << 5) - h + id.charCodeAt(i);
    h |= 0;
  }
  return emojiPool[Math.abs(h) % emojiPool.length];
};

export function NotebooksListPage() {
  const navigate = useNavigate();
  const { data: notebooks, isLoading, error } = useNotebooks();
  const createNotebook = useCreateNotebook();
  const deleteNotebook = useDeleteNotebook();

  const [showModal, setShowModal] = useState(false);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [emoji, setEmoji] = useState(''); // leave empty so we can prefill a random one on open

  const openCreateModal = () => {
    setEmoji(pickRandomEmoji());
    setShowModal(true);
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();

    try {
      const payload = {
        title: title.trim(),
        description: description.trim(),
        emoji: emoji && emoji.trim() ? emoji.trim() : pickRandomEmoji(),
      };

      const newNotebook = await createNotebook.mutateAsync(payload);

      setTitle('');
      setDescription('');
      setEmoji('');
      setShowModal(false);

      navigate(`/notebooks/${newNotebook.id}`);
    } catch {
      // ignore
    }
  };

  const handleDelete = async (notebookId: string, notebookTitle: string) => {
    if (!window.confirm(`Are you sure you want to delete "${notebookTitle}"?`)) return;
    try {
      await deleteNotebook.mutateAsync(notebookId);
    } catch {
      // ignore
    }
  };

  const handleCardClick = (notebookId: string) => {
    navigate(`/notebooks/${notebookId}`);
  };

  if (isLoading) {
    return (
      <div className="notebooks-page">
        <div className="notebooks-loading">
          <div className="loading-spinner"></div>
          <p className="loading-text">Loading notebooks...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="notebooks-page">
        <div className="notebooks-error">⚠️ Failed to load notebooks. Please try again.</div>
      </div>
    );
  }

  return (
    <div className="notebooks-page">
      <div className="notebooks-header">
        <h1 className="notebooks-title">Recent notebooks</h1>
        <button className="create-notebook-button" onClick={openCreateModal}>
          + New Notebook
        </button>
      </div>

      {notebooks && notebooks.length > 0 ? (
        <div className="notebooks-grid">
          {notebooks.map((notebook: Notebook) => {
            // deterministic fallback: use notebook.emoji if present, otherwise hash id to pick an emoji
            const cardEmoji =
              notebook.emoji && notebook.emoji.trim()
                ? notebook.emoji
                : emojiForId(String(notebook.id));

            return (
              <div
                key={notebook.id}
                className="notebook-card"
                onClick={() => handleCardClick(notebook.id)}
              >
                <div className="notebook-emoji">{cardEmoji}</div>
                <h3 className="notebook-title">{notebook.title}</h3>
                <p className="notebook-description">{notebook.description || 'No description'}</p>

                <div className="notebook-footer">
                  <span className="notebook-date">
                    {new Date(notebook.created_at).toLocaleDateString('en-US', {
                      month: 'numeric',
                      day: 'numeric',
                      year: 'numeric',
                    })}
                  </span>
                  <button
                    className="delete-button"
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDelete(notebook.id, notebook.title);
                    }}
                  >
                    Delete
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      ) : (
        <div className="notebooks-empty">
          <div className="empty-icon">📓</div>
          <p className="empty-title">No notebooks yet</p>
          <button className="create-first-notebook-button" onClick={openCreateModal}>
            Create your first notebook
          </button>
        </div>
      )}

      {showModal && (
        <div className="modal-overlay" onClick={() => setShowModal(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2 className="modal-title">Create New Notebook</h2>
              <button className="modal-close" onClick={() => setShowModal(false)}>
                ✕
              </button>
            </div>

            <form onSubmit={handleCreate}>
              <div className="modal-body">
                <div className="form-group">
                  <label>Emoji</label>
                  <input
                    type="text"
                    className="emoji-input"
                    value={emoji}
                    onChange={(e) => setEmoji(e.target.value)}
                    placeholder="📓"
                    maxLength={2}
                  />
                </div>

                <div className="form-group">
                  <label>Title *</label>
                  <input
                    type="text"
                    className="title-input"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    placeholder="Enter notebook title"
                    required
                  />
                </div>

                <div className="form-group">
                  <label>Description</label>
                  <textarea
                    className="description-input"
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Enter notebook description (optional)"
                  />
                </div>
              </div>

              <div className="modal-footer">
                <button
                  type="button"
                  className="cancel-button"
                  onClick={() => setShowModal(false)}
                  disabled={createNotebook.isPending}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="submit-button"
                  disabled={createNotebook.isPending || !title.trim()}
                >
                  {createNotebook.isPending ? 'Creating...' : 'Create'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}