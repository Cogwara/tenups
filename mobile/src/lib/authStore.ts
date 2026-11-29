import * as SecureStore from "expo-secure-store";
import { create } from "zustand";
import { apiFetch } from "@/lib/api";
import type { UserSession } from "@/types/tenups";

const KEY_ACCESS = "tenups_access_token";
const KEY_REFRESH = "tenups_refresh_token";
const KEY_USER = "tenups_user_json";

interface MobileAuthState {
  user: UserSession | null;
  accessToken: string | null;
  refreshToken: string | null;
  hydrated: boolean;
  hydrate: () => Promise<void>;
  refreshSession: () => Promise<string | null>;
  setSession: (user: UserSession, access: string, refresh: string) => Promise<void>;
  updateUser: (user: UserSession) => Promise<void>;
  signOut: () => Promise<void>;
}

export const useAuthStore = create<MobileAuthState>((set, get) => ({
  user: null,
  accessToken: null,
  refreshToken: null,
  hydrated: false,

  hydrate: async () => {
    try {
      const [access, refresh, userStr] = await Promise.all([
        SecureStore.getItemAsync(KEY_ACCESS),
        SecureStore.getItemAsync(KEY_REFRESH),
        SecureStore.getItemAsync(KEY_USER),
      ]);
      const user = userStr ? (JSON.parse(userStr) as UserSession) : null;
      set({ accessToken: access, refreshToken: refresh, user, hydrated: true });
      if (refresh) {
        get().refreshSession().catch(() => {});
      }
    } catch {
      set({ hydrated: true });
    }
  },

  refreshSession: async () => {
    const { refreshToken } = get();
    if (!refreshToken) return null;
    try {
      const res = await apiFetch<{ access: string; refresh?: string }>("/auth/refresh/", {
        method: "POST",
        body: JSON.stringify({ refresh: refreshToken }),
      });
      if (res.access) {
        const nextRefresh = res.refresh || refreshToken;
        await Promise.all([
          SecureStore.setItemAsync(KEY_ACCESS, res.access),
          SecureStore.setItemAsync(KEY_REFRESH, nextRefresh),
        ]);
        set({ accessToken: res.access, refreshToken: nextRefresh });
        return res.access;
      }
    } catch {
      // Refresh token expired — keep user able to browse publicly without sending dead access token
      await Promise.all([
        SecureStore.deleteItemAsync(KEY_ACCESS),
        SecureStore.deleteItemAsync(KEY_REFRESH),
        SecureStore.deleteItemAsync(KEY_USER),
      ]).catch(() => {});
      set({ accessToken: null, refreshToken: null, user: null });
    }
    return null;
  },

  setSession: async (user, access, refresh) => {
    await Promise.all([
      SecureStore.setItemAsync(KEY_ACCESS, access),
      SecureStore.setItemAsync(KEY_REFRESH, refresh),
      SecureStore.setItemAsync(KEY_USER, JSON.stringify(user)),
    ]);
    set({ user, accessToken: access, refreshToken: refresh });
  },

  updateUser: async (user) => {
    await SecureStore.setItemAsync(KEY_USER, JSON.stringify(user));
    set({ user });
  },

  signOut: async () => {
    const { accessToken, refreshToken } = get();
    if (accessToken && refreshToken) {
      apiFetch("/auth/logout/", {
        method: "POST",
        token: accessToken,
        body: JSON.stringify({ refresh: refreshToken }),
      }).catch(() => {});
    }
    await Promise.all([
      SecureStore.deleteItemAsync(KEY_ACCESS),
      SecureStore.deleteItemAsync(KEY_REFRESH),
      SecureStore.deleteItemAsync(KEY_USER),
    ]);
    set({ user: null, accessToken: null, refreshToken: null });
  },
}));
