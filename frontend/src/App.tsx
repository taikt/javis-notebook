import { BrowserRouter, Routes, Route, Navigate, useNavigate, useLocation } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useEffect } from 'react';
import { Layout } from '@/components/Layout';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { LoginPage } from '@/pages/Login';
import { RegisterPage } from '@/pages/Register';
import { NotebooksListPage } from '@/pages/NotebooksList';
import { NotebookDetailPage } from '@/pages/NotebookDetail';
import { authApi } from '@/api/auth';
import { useAuthStore } from '@/store/authStore';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
      staleTime: 5 * 60 * 1000, // 5 minutes
    },
  },
});

// ==================== OAuth Callback Handler Component ====================
function OAuthCallbackHandler({ children }: { children: React.ReactNode }) {
  const navigate = useNavigate();
  const location = useLocation();
  const setAuth = useAuthStore((state) => state.setAuth);
  const clearAuth = useAuthStore((state) => state.clearAuth);

  useEffect(() => {
    const handleOAuthCallback = async () => {
      console.log('🔍 OAuthCallbackHandler checking URL...');
      console.log('📍 Location:', location.pathname, location.search);
      
      // ✅ Parse token from URL query parameter
      const urlParams = new URLSearchParams(location.search);
      const token = urlParams.get('token');
      const error = urlParams.get('error');

      console.log('🔑 Token in URL:', token ? token.substring(0, 20) + '...' : 'null');
      console.log('❌ Error in URL:', error || 'null');

      // ✅ Handle OAuth error
      if (error) {
        console.error('❌ OAuth error detected:', error);
        clearAuth();
        navigate(`/login?error=${error}`, { replace: true });
        return;
      }

      // ✅ Handle OAuth success with token
      if (token) {
        console.log('✅ OAuth token detected, processing...');

        try {
          // ✅ Validate token format
          if (typeof token !== 'string' || token.length < 20) {
            throw new Error('Invalid token format');
          }

          // ✅ Save token to localStorage first
          console.log('💾 Saving token to localStorage...');
          localStorage.setItem('token', token);
          console.log('✅ Token saved');

          // ✅ Fetch user info with new token
          console.log('🔵 Fetching user info...');
          const user = await authApi.getCurrentUser();
          
          if (!user || !user.email) {
            throw new Error('Invalid user data received');
          }
          
          console.log('✅ User authenticated:', user.email);

          // ✅ Update auth store
          console.log('💾 Updating auth store...');
          setAuth(token, user);
          console.log('✅ Auth store updated');

          // ✅ Remove token from URL (security best practice)
          const cleanUrl = window.location.pathname;
          window.history.replaceState({}, document.title, cleanUrl);
          console.log('✅ URL cleaned:', cleanUrl);

          // ✅ Redirect to notebooks page
          console.log('🔄 Navigating to /notebooks...');
          navigate('/notebooks', { replace: true });
          console.log('✅ Navigation triggered');

        } catch (error) {
          console.error('❌ Failed to authenticate with OAuth token:', error);
          console.error('Error details:', error);
          
          // Clean up failed auth
          clearAuth();
          
          // Redirect to login with error
          navigate('/login?error=auth_failed', { replace: true });
        }
      } else {
        console.log('ℹ️ No token in URL, skipping OAuth handling');
      }
    };

    // Only run on mount and when URL search params change
    handleOAuthCallback();
  }, [location.search, navigate, setAuth, clearAuth]);

  return <>{children}</>;
}

// ==================== Main App Component ====================
function AppRoutes() {
  return (
    <Routes>
      {/* ✅ Root route redirects to notebooks (protected by ProtectedRoute) */}
      <Route path="/" element={<Navigate to="/notebooks" replace />} />

      {/* Public routes - Login/Register pages (no Layout/Header) */}
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      {/* Protected routes with Layout (includes Header) */}
      <Route
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        {/* Notebooks list page */}
        <Route path="/notebooks" element={<NotebooksListPage />} />
        
        {/* ✅ NEW: 2-column layout for notebook detail + chat */}
        <Route path="/notebooks/:notebookId" element={<NotebookDetailPage />} />
        <Route path="/notebooks/:notebookId/chat/:conversationId?" element={<NotebookDetailPage />} />
      </Route>

      {/* Catch all - redirect to notebooks */}
      <Route path="*" element={<Navigate to="/notebooks" replace />} />
    </Routes>
  );
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        {/* ✅ OAuth handler wraps all routes and handles ?token=... automatically */}
        <OAuthCallbackHandler>
          <AppRoutes />
        </OAuthCallbackHandler>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;