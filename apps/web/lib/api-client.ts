/**
 * Central HTTP client for the UEIE frontend.
 *
 * Every service function in `services/` goes through `apiFetch` or
 * `apiFetchUpload`. Nothing else calls `fetch()` directly.
 *
 * Auth injection
 * ──────────────
 * `getAccessToken` / `getRefreshSession` are injected at runtime by
 * `configureApiClient()`, called once in `app/layout.tsx`. This avoids a
 * circular import between this module and `store/user-store.ts` (the
 * store imports service functions; service functions import this module).
 *
 * On every authenticated request the current access token is attached as
 * `Authorization: Bearer <token>`. On a 401 response the client attempts
 * one silent token refresh via `refreshSession()`, then retries the
 * original request once with the new token. If the refresh also fails the
 * 401 is re-thrown so the calling component can redirect to `/login`.
 */

import { API_BASE_URL } from "./config";
import type { ErrorResponse, PaginationResponse, SuccessResponse } from "@/types/api";

// ── Auth bridge (injected at runtime to break circular import) ────────────────

type GetAccessToken = () => string | null;
type RefreshSession = () => Promise<boolean>;

let _getAccessToken: GetAccessToken = () => null;
let _refreshSession: RefreshSession = async () => false;

/**
 * Wire the auth store into the API client.
 * Call once in the root layout after the Zustand store is available.
 */
export function configureApiClient(
  getAccessToken: GetAccessToken,
  refreshSession: RefreshSession,
): void {
  _getAccessToken = getAccessToken;
  _refreshSession = refreshSession;
}

// ── Error class ───────────────────────────────────────────────────────────────

/**
 * ApiError — the one error type every API call throws. Carries the
 * backend's own error code/message/details (see app/core/errors.py's
 * ErrorResponse) when the server responded with a structured error, or a
 * generic network-failure message when it never got a response at all.
 */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: unknown;
  /**
   * Seconds to wait before retrying, parsed from the `Retry-After` response
   * header.  Present only for 429 responses that include the header; null
   * otherwise.  The UI should use this to drive a countdown rather than
   * retrying blindly.
   */
  readonly retryAfterSeconds: number | null;

  constructor(
    status: number,
    code: string,
    message: string,
    details: unknown = null,
    retryAfterSeconds: number | null = null,
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
    this.retryAfterSeconds = retryAfterSeconds;
  }

  /** True for errors worth retrying (network failure, timeout, 502/503/504). */
  get isRetryable(): boolean {
    return this.status === 0 || this.status === 502 || this.status === 503 || this.status === 504;
  }

  get isUnauthorized(): boolean {
    return this.status === 401;
  }

  /** True when the server has returned 429 Too Many Requests. */
  get isRateLimited(): boolean {
    return this.status === 429;
  }
}

// ── Options ───────────────────────────────────────────────────────────────────

export interface ApiFetchOptions extends Omit<RequestInit, "body"> {
  body?: unknown;
  /** Number of retry attempts for retryable failures. Defaults to 2 (3 total attempts). */
  retries?: number;
  /** Milliseconds to wait before the first retry; doubles each subsequent attempt. */
  retryDelayMs?: number;
  /** Abort the request after this many milliseconds. */
  timeoutMs?: number;
  /**
   * Set to false to skip attaching the Authorization header for this
   * specific call (used by auth endpoints themselves — login, refresh).
   * Defaults to true.
   */
  withAuth?: boolean;
}

const DEFAULT_RETRIES = 2;
const DEFAULT_RETRY_DELAY_MS = 500;
const DEFAULT_TIMEOUT_MS = 60_000; // 60s — first request cold-starts the embedding model (~8s) + LLM call

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

// ── Public API ────────────────────────────────────────────────────────────────

/**
 * The single fetch wrapper every service function in `services/` goes
 * through — centralised JSON handling, error normalisation, timeout,
 * retry, and auth header injection.
 */
export async function apiFetch<T>(path: string, options: ApiFetchOptions = {}): Promise<T> {
  const { body, headers, withAuth = true, ...rest } = options;
  const authHeaders = withAuth ? buildAuthHeaders() : {};
  const payload = await executeWithRetry<SuccessResponse<T>>(
    path,
    { withAuth, ...rest },
    {
      "Content-Type": "application/json",
      Accept: "application/json",
      ...authHeaders,
      ...headers,
    },
    body === undefined ? undefined : JSON.stringify(body),
  );
  return payload.data;
}

/**
 * Like `apiFetch`, but sends a `FormData` body (multipart) instead of
 * JSON — for file uploads. The browser sets the multipart
 * `Content-Type` boundary itself, so no `Content-Type` is set here.
 */
export async function apiFetchUpload<T>(
  path: string,
  formData: FormData,
  options: Omit<ApiFetchOptions, "body"> = {},
): Promise<T> {
  const { headers, withAuth = true, ...rest } = options;
  const authHeaders = withAuth ? buildAuthHeaders() : {};
  const payload = await executeWithRetry<SuccessResponse<T>>(
    path,
    { withAuth, ...rest },
    { Accept: "application/json", ...authHeaders, ...headers },
    formData,
  );
  return payload.data;
}

/**
 * Like `apiFetch`, but for endpoints using the paginated-list envelope
 * (`{ success, data: T[], pagination }` — see `PaginationResponse<T>`)
 * instead of the plain `{ success, data: T }` envelope. Returns the full
 * envelope (not just `.data`) so callers can read `pagination` too.
 */
export async function apiFetchPaginated<T>(
  path: string,
  options: ApiFetchOptions = {},
): Promise<PaginationResponse<T>> {
  const { body, headers, withAuth = true, ...rest } = options;
  const authHeaders = withAuth ? buildAuthHeaders() : {};
  return executeWithRetry<PaginationResponse<T>>(
    path,
    { withAuth, ...rest },
    {
      "Content-Type": "application/json",
      Accept: "application/json",
      ...authHeaders,
      ...headers,
    },
    body === undefined ? undefined : JSON.stringify(body),
  );
}

// ── Internals ─────────────────────────────────────────────────────────────────

function buildAuthHeaders(): Record<string, string> {
  const token = _getAccessToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

/**
 * Shared retry/timeout/auth-refresh machinery. Returns the raw parsed JSON
 * response body — callers (`apiFetch`, `apiFetchUpload`, `apiFetchPaginated`)
 * decide how to unwrap it, since not every endpoint uses the same envelope
 * shape (plain `{ data }` vs. paginated `{ data, pagination }`).
 */
async function executeWithRetry<TResponseBody>(
  path: string,
  options: Omit<ApiFetchOptions, "body" | "headers">,
  headers: HeadersInit,
  body: BodyInit | undefined,
): Promise<TResponseBody> {
  const {
    retries = DEFAULT_RETRIES,
    retryDelayMs = DEFAULT_RETRY_DELAY_MS,
    timeoutMs = DEFAULT_TIMEOUT_MS,
    withAuth = true,
    ...rest
  } = options;

  const url = `${API_BASE_URL}${path.startsWith("/") ? path : `/${path}`}`;
  const init: RequestInit = { ...rest, headers, body };

  let lastError: ApiError = new ApiError(0, "network_error", "The request could not be completed.");

  for (let attempt = 0; attempt <= retries; attempt += 1) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const response = await fetch(url, { ...init, signal: controller.signal });
      clearTimeout(timeout);

      if (!response.ok) {
        const error = await toApiError(response);

        // ── 401 → attempt one silent token refresh, then retry once ──────────
        if (error.isUnauthorized && withAuth && attempt === 0) {
          const refreshed = await _refreshSession();
          if (refreshed) {
            // Update the Authorization header with the new token and loop.
            const newToken = _getAccessToken();
            if (newToken) {
              (init.headers as Record<string, string>)["Authorization"] =
                `Bearer ${newToken}`;
            }
            continue;
          }
          // Refresh failed — session is gone. Throw as-is so the caller
          // (require-auth.tsx) can redirect to /login.
          throw error;
        }

        if (error.isRetryable && attempt < retries) {
          lastError = error;
          await sleep(retryDelayMs * 2 ** attempt);
          continue;
        }
        // 429 — rate limited.  Do not retry automatically; surface immediately
        // so the caller can show a countdown and respect Retry-After.
        throw error;
      }

      return (await response.json()) as TResponseBody;
    } catch (cause) {
      clearTimeout(timeout);
      if (cause instanceof ApiError) {
        throw cause;
      }
      const networkError = new ApiError(
        0,
        controller.signal.aborted ? "timeout" : "network_error",
        controller.signal.aborted
          ? "The request timed out. Please try again."
          : "Could not reach the server. Check your connection and try again.",
      );
      if (attempt < retries) {
        lastError = networkError;
        await sleep(retryDelayMs * 2 ** attempt);
        continue;
      }
      throw networkError;
    }
  }

  throw lastError;
}

async function toApiError(response: Response): Promise<ApiError> {
  // Parse Retry-After (present on 429 responses) before reading the body,
  // since the body read is fallible.
  const retryAfterRaw = response.headers.get("Retry-After");
  const retryAfterSeconds =
    retryAfterRaw !== null ? (Number.isFinite(Number(retryAfterRaw)) ? Number(retryAfterRaw) : 60) : null;

  try {
    const payload = (await response.json()) as ErrorResponse;
    return new ApiError(
      response.status,
      payload.error.code,
      payload.error.message,
      payload.error.details,
      retryAfterSeconds,
    );
  } catch {
    return new ApiError(
      response.status,
      `http_${response.status}`,
      response.statusText || "Request failed.",
      null,
      retryAfterSeconds,
    );
  }
}
