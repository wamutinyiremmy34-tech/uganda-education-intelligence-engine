import { API_BASE_URL } from "./config";
import type { ErrorResponse, SuccessResponse } from "@/types/api";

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

  constructor(status: number, code: string, message: string, details: unknown = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }

  /** True for errors worth retrying (network failure, timeout, 502/503/504). */
  get isRetryable(): boolean {
    return this.status === 0 || this.status === 502 || this.status === 503 || this.status === 504;
  }
}

export interface ApiFetchOptions extends Omit<RequestInit, "body"> {
  body?: unknown;
  /** Number of retry attempts for retryable failures. Defaults to 2 (3 total attempts). */
  retries?: number;
  /** Milliseconds to wait before the first retry; doubles each subsequent attempt. */
  retryDelayMs?: number;
  /** Abort the request after this many milliseconds. */
  timeoutMs?: number;
}

const DEFAULT_RETRIES = 2;
const DEFAULT_RETRY_DELAY_MS = 500;
const DEFAULT_TIMEOUT_MS = 30_000;

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * The single fetch wrapper every service function in `services/` goes
 * through — centralised JSON handling, error normalisation, timeout, and
 * retry, so no page component ever calls `fetch()` directly.
 */
export async function apiFetch<T>(path: string, options: ApiFetchOptions = {}): Promise<T> {
  const { body, headers, ...rest } = options;
  return executeWithRetry<T>(path, rest, {
    "Content-Type": "application/json",
    Accept: "application/json",
    ...headers,
  }, body === undefined ? undefined : JSON.stringify(body));
}

/**
 * Like ``apiFetch``, but sends a ``FormData`` body (multipart) instead of
 * JSON — for file uploads (see ``services/admin-service.ts``). Shares the
 * exact same retry/timeout/error-normalisation path as ``apiFetch``; the
 * browser sets the multipart ``Content-Type`` boundary itself, so no
 * ``Content-Type`` header is set here.
 */
export async function apiFetchUpload<T>(
  path: string,
  formData: FormData,
  options: Omit<ApiFetchOptions, "body"> = {},
): Promise<T> {
  const { headers, ...rest } = options;
  return executeWithRetry<T>(path, rest, { Accept: "application/json", ...headers }, formData);
}

async function executeWithRetry<T>(
  path: string,
  options: Omit<ApiFetchOptions, "body" | "headers">,
  headers: HeadersInit,
  body: BodyInit | undefined,
): Promise<T> {
  const { retries = DEFAULT_RETRIES, retryDelayMs = DEFAULT_RETRY_DELAY_MS, timeoutMs = DEFAULT_TIMEOUT_MS, ...rest } = options;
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
        if (error.isRetryable && attempt < retries) {
          lastError = error;
          await sleep(retryDelayMs * 2 ** attempt);
          continue;
        }
        throw error;
      }

      const payload = (await response.json()) as SuccessResponse<T>;
      return payload.data;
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
  try {
    const payload = (await response.json()) as ErrorResponse;
    return new ApiError(response.status, payload.error.code, payload.error.message, payload.error.details);
  } catch {
    return new ApiError(response.status, `http_${response.status}`, response.statusText || "Request failed.");
  }
}
