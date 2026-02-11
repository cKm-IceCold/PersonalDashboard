import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';
import axios from 'axios';

// Base Axios instance
const api = axios.create({
  baseURL: 'http://127.0.0.1:8000/auth/', // your Django auth URL
});

export const useAuthStore = create(
  persist(
    (set, get) => ({
      user: null,
      isAuthenticated: false,
      accessToken: null,
      refreshToken: null,
      loading: false,
      error: null,

      // Login method
      login: async (email, password) => {
        set({ loading: true, error: null });
        try {
          const res = await api.post('login/', { email, password });

          const { access, refresh } = res.data;
          const { id, email: userEmail, first_name, last_name } = res.data.user;

          set({
            user: { id, email: userEmail, first_name, last_name },
            isAuthenticated: true,
            accessToken: access,
            refreshToken: refresh,
            loading: false,
          });
        } catch (err) {
          set({ error: err.response?.data || 'Login failed', loading: false });
        }
      },

      // Register method
      register: async (formData) => {
        set({ loading: true, error: null });
        try {
          const res = await api.post('register/', formData);

          const { access_token, refresh_token } = res.data;
          const { id, email, first_name, last_name } = res.data.user;

          set({
            user: { id, email, first_name, last_name },
            isAuthenticated: true,
            accessToken: access_token,
            refreshToken: refresh_token,
            loading: false,
          });
        } catch (err) {
          set({ error: err.response?.data || 'Registration failed', loading: false });
        }
      },

      // Logout method
      logout: () => {
        set({
          user: null,
          isAuthenticated: false,
          accessToken: null,
          refreshToken: null,
        });
      },

      // Check /me endpoint
      checkAuth: async () => {
        const token = get().accessToken;
        if (!token) return;

        set({ loading: true, error: null });

        try {
          const res = await api.get('me/', {
            headers: { Authorization: `Bearer ${token}` },
          });

          const { id, email, first_name, last_name } = res.data;

          set({
            user: { id, email, first_name, last_name },
            isAuthenticated: true,
            loading: false,
          });
        } catch (err) {
          // token invalid → logout
          get().logout();
        }
      },
    }),
    {
      name: 'auth-storage',
      storage: createJSONStorage(() => localStorage),
    }
  )
);
