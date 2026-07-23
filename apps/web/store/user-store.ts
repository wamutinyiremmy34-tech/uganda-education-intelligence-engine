import { create } from "zustand";
import { persist } from "zustand/middleware";

/**
 * User / auth state.
 *
 * Authentication is mocked (no real backend auth endpoint exists yet —
 * see the root README's "Auth" section): `login()` accepts credentials
 * client-side and fabricates a session. Wiring this to a real
 * `POST /api/v1/auth/login` later only means changing this file's
 * `login()` body — every component already consumes it through this
 * store, never `fetch` directly.
 */

export type UserRole = "student" | "teacher" | "admin";

export interface AuthUser {
  id: string;
  name: string;
  email: string;
  role: UserRole;
}

interface UserState {
  user: AuthUser | null;
  isAuthenticated: boolean;
  login: (params: { name: string; email: string; role: UserRole }) => void;
  logout: () => void;
}

export const useUserStore = create<UserState>()(
  persist(
    (set) => ({
      user: null,
      isAuthenticated: false,
      login: ({ name, email, role }) =>
        set({
          user: { id: crypto.randomUUID(), name, email, role },
          isAuthenticated: true,
        }),
      logout: () => set({ user: null, isAuthenticated: false }),
    }),
    { name: "ueie-user" },
  ),
);
