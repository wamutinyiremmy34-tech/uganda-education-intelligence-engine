"use client";

/**
 * ApiClientProvider — wires the Zustand auth store into the API client.
 *
 * Must sit inside the Zustand provider tree (which is implicit — Zustand
 * stores are module-level singletons). Calls `configureApiClient` once
 * on mount so that every `apiFetch` / `apiFetchUpload` call automatically
 * attaches the current Bearer token and can silently refresh on 401.
 *
 * Placed in the root layout so it runs before any page or component
 * makes an API call.
 */

import * as React from "react";

import { configureApiClient } from "@/lib/api-client";
import { useUserStore } from "@/store/user-store";

export function ApiClientProvider({ children }: { children: React.ReactNode }) {
  // Read the two store functions once — they are stable references
  // (Zustand actions never change identity), so no useEffect deps churn.
  const accessToken = useUserStore((s) => s.accessToken);
  const refreshSession = useUserStore((s) => s.refreshSession);

  // Re-configure whenever the access token changes so the client always
  // uses the latest token without needing to re-read the store on every
  // request. The getter closure below captures the store accessor, not
  // the snapshot value, so mid-request token rotations are handled too.
  React.useEffect(() => {
    configureApiClient(
      // Getter — called synchronously at request time to get the freshest token.
      () => useUserStore.getState().accessToken,
      refreshSession,
    );
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [accessToken, refreshSession]);

  return <>{children}</>;
}
