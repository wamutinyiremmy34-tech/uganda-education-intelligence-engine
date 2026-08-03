"use client";

import { useCallback } from "react";
import { toast } from "sonner";

import { ApiError } from "@/lib/api-client";

/**
 * Centralised error → toast mapping — every page that calls a mutation
 * hook reports failures through this, so error presentation (message
 * copy, retryable framing) stays consistent everywhere rather than each
 * page inventing its own `catch` block.
 *
 * HTTP 429 (rate limited): surfaces a dedicated message and respects the
 * `Retry-After` header value when present.  Does not mark 429 as retryable
 * so the input is not re-enabled until the user explicitly acts.
 *
 * HTTP 502/503/504 / network errors: marked as retryable — the user sees
 * "You can try again" and can hit Retry.
 */
export function useApiErrorToast() {
  return useCallback((error: unknown, options?: { title?: string }) => {
    const title = options?.title ?? "Something went wrong";

    if (error instanceof ApiError) {
      if (error.isRateLimited) {
        const waitSeconds = error.retryAfterSeconds ?? 60;
        toast.error("Too many requests", {
          description: `You've sent too many messages. Please wait ${waitSeconds} second${waitSeconds === 1 ? "" : "s"} before trying again.`,
        });
        return;
      }

      toast.error(title, {
        description: error.isRetryable
          ? `${error.message} You can try again.`
          : error.message,
      });
      return;
    }

    toast.error(title, { description: "An unexpected error occurred." });
  }, []);
}
