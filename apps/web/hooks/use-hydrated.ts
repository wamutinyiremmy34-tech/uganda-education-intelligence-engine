"use client";

import { useEffect, useState } from "react";

/**
 * True once the browser has finished hydrating (one tick after mount).
 *
 * Zustand's `persist` middleware reads `localStorage` asynchronously on
 * the client, so a persisted store's initial render always reflects the
 * *pre-hydration* default (e.g. `isAuthenticated: false`) even for an
 * already-logged-in user. Callers that redirect based on persisted state
 * (see `components/auth/require-auth.tsx`) must wait for this to flip
 * true before treating that default as real, or a refresh briefly
 * bounces a logged-in user to `/login`.
 */
export function useHydrated(): boolean {
  const [hydrated, setHydrated] = useState(false);

  useEffect(() => {
    setHydrated(true);
  }, []);

  return hydrated;
}
