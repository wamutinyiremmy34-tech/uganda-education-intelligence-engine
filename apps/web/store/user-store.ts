/**
 * User / auth state — backed by real JWT tokens from the UEIE backend.
 *
 * Token lifecycle
 * ──────────────
 * Access tokens expire in `expires_in` seconds (default: 30 min). This
 * store tracks the exact expiry timestamp and schedules a silent refresh
 * 60 s before expiry via `scheduleRefresh()`. On tab rehydration the
 * store checks whether the persisted token has expired and either uses
 * it, refreshes immediately, or clears the session.
 *
 * Storage
 * ───────
 * Zustand `persist` writes the full state to `localStorage` under the
 * key "ueie-auth". The access token is stored there so api-client.ts can
 * read it synchronously on every request (no async store read needed).
 * The refresh token is also stored so the refresh call can be made after
 * a full page reload without requiring the user to log in again.
 *
 * `useHydrated()` (see hooks/use-hydrated.ts) must still gate any
 * redirect-on-auth logic — localStorage reads happen one tick after the
 * server-rendered pass, same as before.
 */

import { create } from "zustand";
import { persist } from "zustand/middleware";

import {
  apiLogin,
  apiLogout,
  apiRefreshTokens,
  apiRegister,
  toFrontendRole,
  type AuthUser,
  type BackendUserRole,
  type UserRole,
} from "@/services/auth-service";
import { switchConversationUser } from "@/store/conversation-store";

export type { UserRole, BackendUserRole, AuthUser };

// ── State shape ───────────────────────────────────────────────────────────────

export interface AuthState {
  /** Authenticated user. Null when logged out. */
  user: AuthUser | null;
  /** Access token — attached to every API request as `Authorization: Bearer <token>`. */
  accessToken: string | null;
  /** Refresh token — used to silently obtain a new access token before expiry. */
  refreshToken: string | null;
  /**
   * Unix timestamp (ms) when the current access token expires.
   * `Date.now() < accessTokenExpiresAt` → token is still valid.
   */
  accessTokenExpiresAt: number | null;
  /** True once the store has hydrated from localStorage (one tick after mount). */
  isAuthenticated: boolean;

  // ── Actions ────────────────────────────────────────────────────────────────
  login: (email: string, password: string) => Promise<void>;
  register: (name: string, email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  /**
   * Silently exchange the stored refresh token for a new token pair.
   * Called automatically by `scheduleRefresh` and by `api-client.ts`
   * on 401 responses. Returns false if the refresh fails (session ended).
   */
  refreshSession: () => Promise<boolean>;
  /** Alias used by `require-auth.tsx` for role checks. */
  frontendRole: () => UserRole | null;
}

// ── Refresh scheduler ─────────────────────────────────────────────────────────

let _refreshTimer: ReturnType<typeof setTimeout> | null = null;

function cancelRefresh(): void {
  if (_refreshTimer !== null) {
    clearTimeout(_refreshTimer);
    _refreshTimer = null;
  }
}

/**
 * Schedule a silent token refresh 60 s before the access token expires.
 * If `expiresAt` is already in the past (or within 10 s), refresh immediately.
 */
function scheduleRefresh(expiresAt: number, refreshFn: () => Promise<boolean>): void {
  cancelRefresh();
  const msUntilExpiry = expiresAt - Date.now();
  const delay = Math.max(0, msUntilExpiry - 60_000); // 60 s early
  _refreshTimer = setTimeout(() => {
    void refreshFn();
  }, delay);
}

// ── Store ─────────────────────────────────────────────────────────────────────

export const useUserStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      accessToken: null,
      refreshToken: null,
      accessTokenExpiresAt: null,
      isAuthenticated: false,

      frontendRole: () => {
        const role = get().user?.role;
        return role ? toFrontendRole(role) : null;
      },

      login: async (email, password) => {
        const { user, tokens } = await apiLogin(email, password);
        const expiresAt = Date.now() + tokens.expires_in * 1000;
        set({
          user,
          accessToken: tokens.access_token,
          refreshToken: tokens.refresh_token,
          accessTokenExpiresAt: expiresAt,
          isAuthenticated: true,
        });
        scheduleRefresh(expiresAt, get().refreshSession);
        // Switch the conversation store to this user's isolated history.
        switchConversationUser(user.id);
      },

      register: async (name, email, password) => {
        // Registration creates a student account. Then immediately log in
        // so the user has a session without a second round trip.
        await apiRegister(name, email, password);
        await get().login(email, password);
      },

      logout: async () => {
        cancelRefresh();
        const { refreshToken } = get();
        set({
          user: null,
          accessToken: null,
          refreshToken: null,
          accessTokenExpiresAt: null,
          isAuthenticated: false,
        });
        // Best-effort token revocation — don't throw if the server is unreachable.
        if (refreshToken) {
          try {
            await apiLogout(refreshToken);
          } catch {
            // Ignore — session is already cleared client-side.
          }
        }
      },

      refreshSession: async () => {
        const { refreshToken } = get();
        if (!refreshToken) {
          set({
            user: null,
            accessToken: null,
            refreshToken: null,
            accessTokenExpiresAt: null,
            isAuthenticated: false,
          });
          return false;
        }
        try {
          const tokens = await apiRefreshTokens(refreshToken);
          const expiresAt = Date.now() + tokens.expires_in * 1000;
          set({
            accessToken: tokens.access_token,
            refreshToken: tokens.refresh_token,
            accessTokenExpiresAt: expiresAt,
            isAuthenticated: true,
          });
          scheduleRefresh(expiresAt, get().refreshSession);
          return true;
        } catch {
          // Refresh token is expired or revoked — clear the session.
          cancelRefresh();
          set({
            user: null,
            accessToken: null,
            refreshToken: null,
            accessTokenExpiresAt: null,
            isAuthenticated: false,
          });
          return false;
        }
      },
    }),
    {
      name: "ueie-auth",
      // Persist everything including tokens.  The access token is used
      // synchronously by api-client.ts; the refresh token is used to
      // resume a session after a full page reload.
      partialize: (state) => ({
        user: state.user,
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        accessTokenExpiresAt: state.accessTokenExpiresAt,
        isAuthenticated: state.isAuthenticated,
      }),
      // On rehydration: if the access token has expired reschedule/refresh.
      onRehydrateStorage: () => (state) => {
        if (!state) return;
        if (!state.refreshToken) return;

        // Restore the conversation store to this user's history immediately
        // on page reload, before RequireAuth renders.
        if (state.user?.id) {
          switchConversationUser(state.user.id);
        }

        const { accessTokenExpiresAt } = state;
        const isExpired =
          accessTokenExpiresAt === null || Date.now() >= accessTokenExpiresAt - 10_000;

        if (isExpired) {
          void state.refreshSession();
        } else {
          scheduleRefresh(accessTokenExpiresAt, state.refreshSession);
        }
      },
    },
  ),
);
