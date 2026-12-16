import axios, { AxiosError } from 'axios';

// ✅ API base URL from env or default to localhost
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

console.log('🌐 API Base URL:', API_BASE_URL);

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 1000000,
  headers: {
    'Content-Type': 'application/json',
  },
  withCredentials: true,
});

// ==================== Request Interceptor ====================
apiClient.interceptors.request.use(
  (config) => {
    // ✅ FIX: Use only a single key 'token'
    const token = localStorage.getItem('token');
    
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
      console.log('🔑 Token added to request:', token.substring(0, 20) + '...');
    } else {
      console.warn('⚠️ No token found in localStorage');
      console.log('📦 Available localStorage keys:', Object.keys(localStorage));
    }
    
    // ✅ Debug log request
    console.log('🔵 API Request:', {
      method: config.method?.toUpperCase(),
      url: config.url,
      fullURL: `${config.baseURL}${config.url}`,
      hasToken: !!token,
      hasAuthHeader: !!config.headers.Authorization
    });
    
    return config;
  },
  (error) => {
    console.error('❌ Request interceptor error:', error);
    return Promise.reject(error);
  }
);

// ==================== Response Interceptor ====================
apiClient.interceptors.response.use(
  (response) => {
    console.log('✅ API Response SUCCESS:', {
      method: response.config.method?.toUpperCase(),
      url: response.config.url,
      status: response.status,
      statusText: response.statusText
    });
    return response;
  },
  (error: AxiosError) => {
    console.error('❌ API Response ERROR:', {
      method: error.config?.method?.toUpperCase(),
      url: error.config?.url,
      status: error.response?.status,
      statusText: error.response?.statusText,
      data: error.response?.data
    });

    // ✅ Handle 401/403 Unauthorized
    if (error.response?.status === 401 || error.response?.status === 403) {
      console.warn('🔒 Unauthorized - Token invalid or expired');
      
      // ✅ Clear token from localStorage
      localStorage.removeItem('token');
      
      // ✅ Clear Zustand store
      localStorage.removeItem('auth-storage');
      
      // ✅ Redirect to login (only if not already on login page)
      const currentPath = window.location.pathname;
      if (!currentPath.includes('/login') && currentPath !== '/') {
        console.log('🔄 Redirecting to login...');
        window.location.href = '/login?error=session_expired';
      }
    }

    // ✅ Handle 404 Not Found
    if (error.response?.status === 404) {
      console.warn('🔍 404 Not Found:', error.config?.url);
    }

    // ✅ Handle 422 Validation Error
    if (error.response?.status === 422) {
      console.warn('⚠️ 422 Validation Error:', error.response.data);
    }

    // ✅ Handle 500 Server Error
    if (error.response?.status === 500) {
      console.error('🔥 500 Internal Server Error');
    }

    // ✅ Handle Network Errors (no response)
    if (!error.response) {
      console.error('🌐 Network Error - Cannot reach server:', {
        message: error.message,
        code: error.code
      });
    }

    return Promise.reject(error);
  }
);

export default apiClient;