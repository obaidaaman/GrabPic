import axios from 'axios';
import { useAuthStore } from '@/stores/auth';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
});

// Request Interceptor: Attach Token
api.interceptors.request.use(
  (config) => {
    const authStore = useAuthStore();
    if (authStore.token) {
      config.headers.Authorization = `Bearer ${authStore.token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response Interceptor: Handle Token Refresh
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    const authStore = useAuthStore();

    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;

      try {
        const { access_token, refresh_token } = await apiService.auth.refresh(authStore.refreshToken);
        authStore.setTokens(access_token, refresh_token);
        api.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;
        originalRequest.headers.Authorization = `Bearer ${access_token}`;
        return api(originalRequest);
      } catch (refreshError) {
        authStore.logout();
        window.location.href = '/login';
        return Promise.reject(refreshError);
      }
    }
    return Promise.reject(error);
  }
);

export const apiService = {
  auth: {
    faceAuth: (file) => {
      const formData = new FormData();
      formData.append('file', file);
      return api.post('/auth/face', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      }).then(res => res.data);
    },
    refresh: (refreshToken) => api.post('/auth/refresh', { refresh_token: refreshToken }).then(res => res.data),
    logout: () => api.post('/auth/logout').then(res => res.data),
  },
  spaces: {
    create: (space_name, space_password) => api.post('/users/spaces/', { space_name, space_password, created_by: '' }).then(res => res.data),
    getAll: () => api.get('/users/spaces/').then(res => res.data),
    join: (space_name, space_password) => api.post('/users/spaces/join', { space_name, space_password }).then(res => res.data),
    getImages: (space_id) => api.get(`/users/spaces/images`, { params: { space_id } }).then(res => res.data),
  },
  files: {
    getPresignedUrls: (fileNames, space_id) => api.post('/files/url', { fileName: fileNames, space_id }).then(res => res.data),
    uploadFiles: (storagePaths, space_id, email) => api.post('/files/upload', { storagePaths, space_id, email }).then(res => res.data),
    getJobStatus: (job_id) => api.get('/files/status', { params: { job_id } }).then(res => res.data),
  },
  health: {
    check: () => api.get('/health').then(res => res.data),
  }
};

export default api;
