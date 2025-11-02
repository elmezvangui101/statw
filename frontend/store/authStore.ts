import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { User, SubscriptionTier } from '@/types';
import apiClient from '@/lib/api';

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, username: string, password: string) => Promise<void>;
  logout: () => void;
  setUser: (user: User | null) => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      isAuthenticated: false,
      isLoading: false,

      login: async (email: string, password: string) => {
        set({ isLoading: true });
        try {
          await apiClient.login({ email, password });
          // In production, fetch user profile after login
          // For now, create a mock user object
          set({
            user: {
              id: 1,
              email,
              username: email.split('@')[0],
              subscription_tier: 'free',
              created_at: new Date().toISOString(),
            },
            isAuthenticated: true,
            isLoading: false,
          });
        } catch (error) {
          set({ isLoading: false });
          throw error;
        }
      },

      register: async (email: string, username: string, password: string) => {
        set({ isLoading: true });
        try {
          await apiClient.register({ email, username, password });
          set({
            user: {
              id: 1,
              email,
              username,
              subscription_tier: 'free',
              created_at: new Date().toISOString(),
            },
            isAuthenticated: true,
            isLoading: false,
          });
        } catch (error) {
          set({ isLoading: false });
          throw error;
        }
      },

      logout: () => {
        apiClient.logout();
        set({ user: null, isAuthenticated: false });
      },

      setUser: (user: User | null) => {
        set({ user, isAuthenticated: !!user });
      },
    }),
    {
      name: 'auth-storage',
    }
  )
);
