import { defineStore } from 'pinia';
import { ref } from 'vue';
import { apiService } from '@/services/api';

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem('access_token') || null);
  const refreshToken = ref(localStorage.getItem('refresh_token') || null);
  const user = ref(JSON.parse(localStorage.getItem('user')) || null);

  const setTokens = (accessToken, newRefreshToken) => {
    token.value = accessToken;
    refreshToken.value = newRefreshToken;
    localStorage.setItem('access_token', accessToken);
    localStorage.setItem('refresh_token', newRefreshToken);
  };

  const setUser = (userData) => {
    user.value = userData;
    localStorage.setItem('user', JSON.stringify(userData));
  };

  const loginWithFace = async (file) => {
    try {
      const response = await apiService.auth.faceAuth(file);
      if (response.token && response.refresh_token) {
        setTokens(response.token, response.refresh_token);
      }
      setUser({
        id: response.id,
        username: response.username,
        email: response.email,
        is_new_user: response.is_new_user,
        is_profile_complete: response.is_profile_complete,
      });
      return response;
    } catch (error) {
      console.error('Face auth failed:', error);
      throw error;
    }
  };

  const logout = async () => {
    try {
      if (token.value) {
        await apiService.auth.logout();
      }
    } catch (error) {
      console.error('Logout failed:', error);
    } finally {
      token.value = null;
      refreshToken.value = null;
      user.value = null;
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      localStorage.removeItem('user');
    }
  };

  return {
    token,
    refreshToken,
    user,
    setTokens,
    setUser,
    loginWithFace,
    logout,
  };
});
