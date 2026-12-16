import { Navigate, useLocation } from 'react-router-dom';
import { useAuthStore } from '@/store/authStore';
import { useEffect, useState } from 'react';

interface ProtectedRouteProps {
  children: React.ReactNode;
}

export const ProtectedRoute = ({ children }: ProtectedRouteProps) => {
  const token = useAuthStore((state) => state.token);
  const user = useAuthStore((state) => state.user);
  const setAuth = useAuthStore((state) => state.setAuth);
  const clearAuth = useAuthStore((state) => state.clearAuth);
  const location = useLocation();
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const checkAuth = async () => {
      console.log('🔒 ProtectedRoute check:', {
        hasToken: !!token,
        hasUser: !!user,
        path: location.pathname
      });

      // ✅ If no token, stop loading and redirect
      if (!token) {
        console.log('❌ No token found - redirecting to login');
        setLoading(false);
        return;
      }

      // ✅ If token exists but no user, fetch user info
      if (token && !user) {
        console.log('🔵 Token exists but no user, fetching user...');
        
        try {
          // Fetch user info from API
          const response = await fetch('http://localhost:8000/api/v1/auth/me', {
            headers: {
              'Authorization': `Bearer ${token}`
            }
          });

          if (!response.ok) {
            throw new Error(`HTTP ${response.status}: Failed to fetch user`);
          }

          const userData = await response.json();
          console.log('✅ User fetched:', userData.email);
          
          // Update store with user data
          setAuth(token, userData);
        } catch (error) {
          console.error('❌ Failed to fetch user:', error);
          console.log('🧹 Clearing invalid auth...');
          clearAuth();
        }
      }

      setLoading(false);
    };

    checkAuth();
  }, [token, user, setAuth, clearAuth, location.pathname]);

  // ✅ Show loading state while checking auth
  if (loading) {
    return (
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        minHeight: '100vh',
        fontSize: '18px',
        color: '#666',
        fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
      }}>
        <div style={{ textAlign: 'center' }}>
          <div style={{
            border: '3px solid #f3f3f3',
            borderTop: '3px solid #667eea',
            borderRadius: '50%',
            width: '40px',
            height: '40px',
            animation: 'spin 1s linear infinite',
            margin: '0 auto 20px'
          }}></div>
          <p>Loading...</p>
        </div>
        <style>{`
          @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
          }
        `}</style>
      </div>
    );
  }

  // ✅ If not authenticated, redirect to login
  if (!token || !user) {
    console.log('❌ Not authenticated - redirecting to login from:', location.pathname);
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  // ✅ Authenticated, render protected content
  console.log('✅ Authenticated - rendering protected content');
  return <>{children}</>;
};