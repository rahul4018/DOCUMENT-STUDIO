import { create } from "zustand";
import { api, type User } from "../services/api";

type AuthState = {
  user: User | null;
  loading: boolean;
  refresh: () => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, username: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
};

export const useAuth = create<AuthState>((set) => ({
  user: null,
  loading: true,
  refresh: async () => {
    try {
      await api.ensureCsrf();
      const user = await api.me();
      set({ user, loading: false });
    } catch {
      set({ user: null, loading: false });
    }
  },
  login: async (email, password) => {
    await api.ensureCsrf();
    const user = await api.login({ email, password });
    set({ user });
  },
  register: async (email, username, password) => {
    await api.ensureCsrf();
    const user = await api.register({ email, username, password });
    set({ user });
  },
  logout: async () => {
    await api.logout();
    set({ user: null });
  },
}));
