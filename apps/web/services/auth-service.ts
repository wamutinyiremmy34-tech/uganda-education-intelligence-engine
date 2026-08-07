/**
 * Auth service — thin wrappers around the UEIE backend auth endpoints.
 *
 * All four backend roles map here:
 *   student | teacher | administrator | super_administrator
 *
 * These functions are intentionally dependency-free (no Zustand import)
 * so the user store can call them and the rest of the codebase can test
 * them in isolation without a store.
 */

import { apiFetch } from "@/lib/api-client";

// ── Shared types ──────────────────────────────────────────────────────────────

/** All four backend roles — kept in sync with app/auth/models/enums.py */
export type BackendUserRole = "student" | "teacher" | "administrator" | "super_administrator";

/**
 * Frontend-visible role alias — maps backend roles to their UI-facing tier.
 * `super_admin` is distinct from `admin` (unlike the other three, which map
 * 1:1) so Super-Administrator-only sections (e.g. Knowledge Management) can
 * gate strictly, while every `admin`-gated route keeps working for
 * `super_admin` users too via `ADMIN_TIER_ROLES` below.
 */
export type UserRole = "student" | "teacher" | "admin" | "super_admin";

/**
 * Every frontend role that should see/access "admin-tier" routes (the
 * existing `/admin` document-ingestion page, and anywhere else gated to
 * "at least administrator"). Use this instead of a bare `"admin"` check so
 * super-admins are never accidentally excluded from admin-tier features.
 */
export const ADMIN_TIER_ROLES: UserRole[] = ["admin", "super_admin"];

export interface AuthUser {
  id: string;
  name: string;
  email: string;
  /** Raw backend role — use `toFrontendRole` for UI display */
  role: BackendUserRole;
  is_active: boolean;
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
  /** Seconds until the access token expires */
  expires_in: number;
}

export interface LoginResponseData {
  user: AuthUser;
  tokens: TokenPair;
}

// ── Mappers ───────────────────────────────────────────────────────────────────

/**
 * Map each backend role to its frontend-facing tier. `super_administrator`
 * maps to its own `"super_admin"` value (not collapsed into `"admin"`) so
 * Super-Admin-only UI can gate strictly — see `ADMIN_TIER_ROLES` for the
 * "admin or higher" check most existing admin-tier routes actually want.
 */
export function toFrontendRole(role: BackendUserRole): UserRole {
  if (role === "administrator") return "admin";
  if (role === "super_administrator") return "super_admin";
  return role;
}

// ── API calls ─────────────────────────────────────────────────────────────────

/** POST /api/v1/auth/login — authenticate with email + password. */
export function apiLogin(email: string, password: string): Promise<LoginResponseData> {
  return apiFetch<LoginResponseData>("/auth/login", {
    method: "POST",
    body: { email, password },
  });
}

/** POST /api/v1/auth/register — create a new student account. */
export function apiRegister(
  name: string,
  email: string,
  password: string,
): Promise<AuthUser> {
  return apiFetch<AuthUser>("/auth/register", {
    method: "POST",
    body: { name, email, password },
  });
}

/**
 * POST /api/v1/auth/refresh — exchange a refresh token for a new token pair.
 * Called automatically by the auth store before expiry.
 */
export function apiRefreshTokens(refresh_token: string): Promise<TokenPair> {
  return apiFetch<TokenPair>("/auth/refresh", {
    method: "POST",
    body: { refresh_token },
  });
}

/**
 * POST /api/v1/auth/logout — revoke the current refresh token.
 * Idempotent — safe to call even if the token is already invalid.
 */
export function apiLogout(refresh_token: string): Promise<{ message: string }> {
  return apiFetch<{ message: string }>("/auth/logout", {
    method: "POST",
    body: { refresh_token },
  });
}

/** GET /api/v1/auth/me — fetch the current authenticated user. */
export function apiGetMe(): Promise<AuthUser> {
  return apiFetch<AuthUser>("/auth/me", { method: "GET" });
}
