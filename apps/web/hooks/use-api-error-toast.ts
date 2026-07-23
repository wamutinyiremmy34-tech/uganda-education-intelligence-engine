"use client";

import { useCallback } from "react";
import { toast } from "sonner";

import { ApiError } from "@/lib/api-client";

/**
 * Centralised error -> toast mapping — every page that calls a mutation
 * hook reports failures through this, so error presentation (message
 * copy, retryable framing) stays consistent everywhere rather than each
 * page inventing its own `catch` block.
 */
export function useApiErrorToast() {
  return useCallback((error: unknown, options?: { title?: string }) => {
    const title = options?.title ?? "Something went wrong";
    if (error instanceof ApiError) {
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
