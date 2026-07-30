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

/** Frontend-visible role alias — maps administrator variants to "admin" for UI purposes. */
export type UserRole = "student" | "teacher" | "admin";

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
 * Collapse the four backend roles into the three the UI cares about.
 * Both `administrator` and `super_administrator` map to "admin".
 */
export function toFrontendRole(role: BackendUserRole): UserRole {
  if (role === "administrator" || role === "super_administrator") return "admin";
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
): Promise<{ user: AuthUser }> {
  return apiFetch<{ user: AuthUser }>("/auth/register", {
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
