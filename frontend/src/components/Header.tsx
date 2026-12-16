import { useEffect, useState } from 'react';
import { useNavigate, useParams, useLocation } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';
import { authApi } from '../api/auth';
import { useNotebook } from '../api/hooks/useNotebooks';
import '../styles/Header.css';

export const Header = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { notebookId } = useParams<{ notebookId: string }>();
  const user = useAuthStore((state) => state.user);
  const clearAuth = useAuthStore((state) => state.clearAuth);

  const { data: notebook } = useNotebook(notebookId || '');

  const [avatarError, setAvatarError] = useState(false);

  useEffect(() => {
    // debug: inspect user object and avatar fields
    console.log('current user:', user);
    setAvatarError(false);
  }, [user]);

  useEffect(() => {
    if (location.pathname === '/notebooks' || location.pathname === '/') {
      document.title = 'JavisNotebook';
    } else if (notebook) {
      document.title = `${notebook.title} - Javis`;
    } else if (notebookId) {
      document.title = 'Loading... - Javis';
    }
  }, [location.pathname, notebook, notebookId]);

  const handleLogout = async () => {
    try {
      await authApi.logout();
    } catch {
      // ignore
    } finally {
      clearAuth();
      navigate('/login', { replace: true });
    }
  };

  const handleBack = () => {
    navigate('/notebooks');
  };

  const isNotebookDetailPage = location.pathname.includes('/notebooks/') && notebookId;

  return (
    <header className="bg-white border-b border-gray-200 sticky top-0 shadow-sm" style={{ zIndex: 50 }}>
      {/* full-width inner row with small horizontal padding so title+emoji sit close to left edge */}
      <div className="flex items-center justify-between h-16 px-2">
        {/* Left: Logo/emoji + Title */}
        <div className="flex items-center gap-3 left-group">
          {isNotebookDetailPage && notebook ? (
            <>
              <button
                onClick={handleBack}
                className="flex items-center justify-center w-9 h-9 rounded-lg hover:bg-gray-100 transition-colors"
                aria-label="Go back to notebooks"
              >
                <span className="text-2xl select-none">{notebook.emoji || '📓'}</span>
              </button>
              <h1 className="text-xl font-semibold text-gray-900 flex items-center gap-2">
                {notebook.title}
              </h1>
            </>
          ) : (
            <h1 className="text-3xl font-extrabold text-gray-900 flex items-center gap-2">
              📚 JavisNotebook
            </h1>
          )}
        </div>

        {/* Right: User info + Logout */}
        <div className="flex items-center gap-4">
          {user && (
            <div className="flex items-center gap-2 text-sm text-gray-700">
              {(() => {
                const src = user?.avatar_url;
                if (src && !avatarError) {
                  return (
                    <img
                      src={src}
                      alt={user.display_name || user.email}
                      className="w-8 h-8 rounded-full border border-gray-200"
                      onError={(e) => {
                        console.error('Avatar failed to load:', src, e);
                        setAvatarError(true);
                      }}
                    />
                  );
                }
                return (
                  <div className="w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center text-blue-600 font-semibold">
                    {(user.display_name || user.email || '?').charAt(0).toUpperCase()}
                  </div>
                );
              })()}
              <span className="font-medium hidden sm:inline">
                {user.display_name || user.email}
              </span>
            </div>
          )}

          <button
            onClick={handleLogout}
            className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden>
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
            </svg>
            <span className="hidden sm:inline">Logout</span>
          </button>
        </div>
      </div>
    </header>
  );
};