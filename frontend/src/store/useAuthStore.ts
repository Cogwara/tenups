"use client";

import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { UserSession } from "@/types/tenups";

interface AuthState {
  user: UserSession | null;
  accessToken: string | null;
  refreshToken: string | null;
  setSession: (user: UserSession, accessToken: string, refreshToken: string) => void;
  setUser: (user: UserSession | null) => void;
  clearSession: () => void;
  isEditorial: () => boolean;
}

const EDITORIAL_ROLES = new Set([
  "super_admin",
  "administrator",
  "editor",
  "author",
  "contributor",
]);

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      accessToken: null,
      refreshToken: null,
      setSession: (user, accessToken, refreshToken) =>
        set({ user, accessToken, refreshToken }),
      setUser: (user) => set({ user }),
      clearSession: () => set({ user: null, accessToken: null, refreshToken: null }),
      isEditorial: () => {
        const u = get().user;
        return Boolean(u && EDITORIAL_ROLES.has(u.role_slug));
      },
    }),
    {
      name: "tenups-auth-v1",
    }
  )
);
