import { useState, useEffect } from 'react';
import type { FormEvent } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useAuthStore } from '@/store/authStore';
import { authApi } from '@/api/auth';
import { Input } from '@/components/Input';
import { Button } from '@/components/Button';

export const LoginPage = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { token, setAuth } = useAuthStore();
  
  // Form state
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  // Check for existing token or OAuth callback
  useEffect(() => {
    // Handle OAuth callback with token
    const tokenFromUrl = searchParams.get('token');
    if (tokenFromUrl) {
      console.log('✅ Received token from OAuth callback:', tokenFromUrl.slice(0, 20) + '...');
      
      // ✅ FIX: Store with correct key 'token' (not 'access_token')
      localStorage.setItem('token', tokenFromUrl);
      
      // Fetch user info with the token
      authApi.getCurrentUser()
        .then((user) => {
          console.log('✅ Fetched user info:', user.email);
          // ✅ FIX: Correct order - setAuth(token, user)
          setAuth(tokenFromUrl, user);
          navigate('/notebooks', { replace: true });
        })
        .catch((err) => {
          console.error('❌ Failed to fetch user info:', err);
          setError('Failed to complete login. Please try again.');
          localStorage.removeItem('token');
        });
      
      return;
    }

    // If already logged in, redirect
    if (token) {
      console.log('✅ Already logged in, redirecting to notebooks');
      navigate('/notebooks', { replace: true });
    }
  }, [token, navigate, setAuth, searchParams]);

  // Google OAuth login
  const handleGoogleLogin = () => {
    console.log('🔐 Initiating Google OAuth');
    authApi.googleLogin();
  };

  // Email/password login
  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);

    console.log('🔐 Login attempt:', { email, passwordLength: password.length });

    try {
      const response = await authApi.login(email, password);
      
      console.log('✅ Login API response:', {
        hasAccessToken: !!response.access_token,
        tokenLength: response.access_token?.length,
        user: response.user.email
      });

      // ✅ FIX: Extract access_token from response
      const tokenString = response.access_token;
      const user = response.user;

      if (!tokenString || typeof tokenString !== 'string') {
        throw new Error('Invalid token received from server');
      }

      if (!user || !user.email) {
        throw new Error('Invalid user data received from server');
      }

      // ✅ Save to localStorage with key 'token'
      console.log('💾 Saving token to localStorage...');
      localStorage.setItem('token', tokenString);
      console.log('✅ Token saved:', tokenString.substring(0, 20) + '...');

      // ✅ Update auth store with correct order: setAuth(token, user)
      console.log('💾 Updating auth store...');
      setAuth(tokenString, user);
      console.log('✅ Auth store updated');
      
      console.log('✅ Auth stored, redirecting to notebooks');
      
      // Redirect to notebooks
      navigate('/notebooks', { replace: true });
      
    } catch (err: any) {
      console.error('❌ Login error:', err);
      console.error('Error response:', err.response?.data);
      
      const errorMessage = err.response?.data?.detail || err.message || 'Login failed';
      setError(errorMessage);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-500 via-purple-500 to-pink-500 px-4">
      <div className="max-w-md w-full space-y-8">
        {/* Card */}
        <div className="bg-white/95 backdrop-blur-sm p-8 rounded-2xl shadow-2xl border border-white/20">
          {/* Header */}
          <div className="text-center mb-8">
            <div className="flex items-center justify-center gap-3 mb-4">
              <div className="text-5xl">📚</div>
              <h1 className="text-3xl font-bold text-gray-900">NotebookLM</h1>
            </div>
            <p className="text-sm text-gray-600">Your intelligent document assistant</p>
          </div>

          {/* Error alert */}
          {error && (
            <div className="mb-6 bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg flex items-start gap-3">
              <svg className="w-5 h-5 mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
              </svg>
              <span className="text-sm">{error}</span>
            </div>
          )}

          {/* Login Form */}
          <form onSubmit={handleSubmit} className="space-y-5">
            {/* Email Input */}
            <Input
              id="email"
              name="email"
              type="email"
              label="Email address"
              placeholder="you@example.com"
              autoComplete="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              disabled={isLoading}
              leftIcon={
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 12a4 4 0 10-8 0 4 4 0 008 0zm0 0v1.5a2.5 2.5 0 005 0V12a9 9 0 10-9 9m4.5-1.206a8.959 8.959 0 01-4.5 1.207" />
                </svg>
              }
            />

            {/* Password Input */}
            <Input
              id="password"
              name="password"
              type="password"
              label="Password"
              placeholder="Enter your password"
              autoComplete="current-password"
              required
              minLength={8}
              maxLength={72}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              disabled={isLoading}
              helperText="Minimum 8 characters"
            />

            {/* Submit Button */}
            <Button
              type="submit"
              variant="primary"
              size="lg"
              isLoading={isLoading}
              className="w-full"
            >
              Sign in
            </Button>
          </form>

          {/* Divider */}
          <div className="relative my-6">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-gray-300"></div>
            </div>
            <div className="relative flex justify-center text-sm">
              <span className="px-2 bg-white text-gray-500">Or continue with</span>
            </div>
          </div>

          {/* Google Sign In Button */}
          <Button
            type="button"
            variant="outline"
            size="lg"
            onClick={handleGoogleLogin}
            className="w-full"
            leftIcon={
              <svg className="w-5 h-5" viewBox="0 0 24 24">
                <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
                <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
                <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/>
                <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
              </svg>
            }
          >
            Sign in with Google
          </Button>

          {/* Sign up link */}
          <div className="mt-6 text-center">
            <p className="text-sm text-gray-600">
              Don't have an account?{' '}
              <a 
                href="/register" 
                className="font-medium text-blue-600 hover:text-blue-500 hover:underline"
              >
                Sign up
              </a>
            </p>
          </div>
        </div>

        {/* Footer */}
        <p className="text-center text-xs text-white/80">
          By signing in, you agree to our{' '}
          <a href="/terms" className="underline hover:text-white">Terms of Service</a>
          {' '}and{' '}
          <a href="/privacy" className="underline hover:text-white">Privacy Policy</a>
        </p>
      </div>
    </div>
  );
};