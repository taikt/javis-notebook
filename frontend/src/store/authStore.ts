import { create } from 'zustand';

interface User {
  id: string;
  email: string;
  display_name: string | null;
  avatar_url: string | null;
  created_at: string;
}

interface AuthState {
  token: string | null;
  user: User | null;
  setAuth: (token: string, user: User) => void;
  clearAuth: () => void;
  logout: () => void;
  isAuthenticated: () => boolean;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  // ✅ Initialize from localStorage on app start
  token: localStorage.getItem('token') || null,
  user: null,
  
  // ✅ Set auth (save token and user)
  setAuth: (token: string, user: User) => {
    console.log('✅ authStore.setAuth called with:', {
      token: token.substring(0, 20) + '...',
      user: user.email
    });
    
    // Save to localStorage
    localStorage.setItem('token', token);
    
    // Update store
    set({ token, user });
    
    console.log('✅ Auth store updated successfully');
  },
  
  // ✅ Clear auth (logout)
  clearAuth: () => {
    console.log('🚪 Clearing auth store...');
    
    // ✅ Clear all possible token keys from localStorage
    localStorage.removeItem('token');
    localStorage.removeItem('access_token');
    localStorage.removeItem('auth_token');
    
    // ✅ Clear Zustand persist storage (if using persist middleware)
    localStorage.removeItem('auth-storage');
    
    // ✅ Reset state to null
    set({ 
      token: null, 
      user: null 
    });
    
    console.log('✅ Auth cleared - token and user are now null');
    console.log('📦 Current localStorage keys:', Object.keys(localStorage));
  },
  
  // ✅ Logout alias
  logout: () => {
    get().clearAuth();
  },
  
  // ✅ Check if user is authenticated
  isAuthenticated: () => {
    const state = get();
    const isAuth = !!(state.token && state.user);
    console.log('🔍 isAuthenticated check:', {
      hasToken: !!state.token,
      hasUser: !!state.user,
      result: isAuth
    });
    return isAuth;
  },
}));