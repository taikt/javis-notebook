import apiClient from './client';
import type { User } from '@/types/api';

// ✅ Auth response type
export interface AuthResponse {
  access_token: string;
  token_type?: string;
  user: User;
}

export const authApi = {
  // ==================== Email/Password Auth ====================
  
  /**
   * ✅ Email/Password registration with validation
   */
  async register(
    email: string, 
    password: string, 
    displayName?: string
  ): Promise<AuthResponse> {
    console.log('🔵 authApi.register called:', { 
      email, 
      displayName, 
      passwordLength: password.length 
    });
    
    // ✅ Client-side validation
    if (password.length < 8) {
      throw new Error('Password must be at least 8 characters long');
    }
    
    if (password.length > 72) {
      throw new Error('Password cannot be longer than 72 characters');
    }
    
    // Check password strength
    const hasUppercase = /[A-Z]/.test(password);
    const hasLowercase = /[a-z]/.test(password);
    const hasDigit = /[0-9]/.test(password);
    
    if (!hasUppercase || !hasLowercase || !hasDigit) {
      throw new Error('Password must contain uppercase, lowercase, and digit characters');
    }
    
    const payload = { 
      email, 
      password,
      display_name: displayName 
    };
    
    console.log('📤 POST /auth/register payload:', { ...payload, password: '***' });
    
    try {
      const { data } = await apiClient.post<AuthResponse>('/auth/register', payload);
      console.log('✅ Register API response:', { 
        user: data.user.email, 
        hasToken: !!data.access_token 
      });
      return data;
    } catch (error: any) {
      console.error('❌ Register API error:', error.response?.data || error.message);
      throw error;
    }
  },

  /**
   * ✅ Email/Password login
   */
  async login(email: string, password: string): Promise<AuthResponse> {
    console.log('🔵 authApi.login called:', { 
      email, 
      passwordLength: password.length 
    });
    
    // ✅ Truncate password if too long (for backward compatibility)
    const trimmedPassword = password.length > 72 ? password.slice(0, 72) : password;
    
    if (trimmedPassword !== password) {
      console.warn('⚠️ Password truncated to 72 characters');
    }
    
    const payload = { email, password: trimmedPassword };
    console.log('📤 POST /auth/login payload:', { 
      email, 
      passwordLength: trimmedPassword.length 
    });
    
    try {
      const { data } = await apiClient.post<AuthResponse>('/auth/login', payload);
      console.log('✅ Login API response:', { 
        user: data.user.email, 
        hasToken: !!data.access_token 
      });
      return data;
    } catch (error: any) {
      console.error('❌ Login API error:', error.response?.data || error.message);
      throw error;
    }
  },

  // ==================== Google OAuth ====================

  /**
   * ✅ Initiate Google OAuth flow
   * Redirects to backend which redirects to Google
   */
  googleLogin(): void {
    console.log('🔵 authApi.googleLogin - Redirecting to backend OAuth endpoint');
    const backendUrl = apiClient.defaults.baseURL || 'http://localhost:8000/api/v1';
    const oauthUrl = `${backendUrl}/auth/google/login`;
    console.log('🔗 OAuth URL:', oauthUrl);
    window.location.href = oauthUrl;
  },

  /**
   * ✅ Alternative: Google OAuth with JWT credential (if using Google button library)
   * This is NOT used in current flow - backend handles OAuth redirect
   */
  async googleLoginWithCredential(credential: string): Promise<AuthResponse> {
    console.log('🔵 authApi.googleLoginWithCredential called');
    try {
      const { data } = await apiClient.post<AuthResponse>('/auth/google', { credential });
      console.log('✅ Google login response:', { 
        user: data.user.email, 
        hasToken: !!data.access_token 
      });
      return data;
    } catch (error: any) {
      console.error('❌ Google login API error:', error.response?.data || error.message);
      throw error;
    }
  },

  // ==================== User Info & Logout ====================

  /**
   * ✅ Get current authenticated user
   * Used after OAuth callback to fetch user details
   */
  async getCurrentUser(): Promise<User> {
    console.log('🔵 authApi.getCurrentUser called');
    
    try {
      const { data } = await apiClient.get<User>('/auth/me');
      console.log('✅ Current user fetched:', {
        id: data.id,
        email: data.email,
        display_name: data.display_name
      });
      return data;
    } catch (error: any) {
      console.error('❌ getCurrentUser API error:', error.response?.data || error.message);
      throw error;
    }
  },

  /**
   * ✅ Logout - revoke token on server
   */
  async logout(): Promise<void> {
    console.log('🔵 authApi.logout called');
    
    try {
      await apiClient.post('/auth/logout');
      console.log('✅ Logout API success - token revoked on server');
    } catch (error: any) {
      console.error('❌ Logout API error:', error.response?.data || error.message);
      // Don't throw - still clear local storage even if API call fails
      console.warn('⚠️ Continuing with local logout despite API error');
    }
  },
};