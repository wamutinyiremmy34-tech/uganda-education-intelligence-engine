"use client";

import * as React from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

function makeQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        // 30 s before data is considered stale — avoids refetching on every
        // component mount during normal in-app navigation.
        staleTime: 30_000,
        // Retry once on transient failures (network hiccup, 502).
        // Keeping this low prevents the knowledge page (501 stub) from
        // firing 3 requests before showing the "not implemented" state.
        retry: 1,
        // Don't refetch just because the user switched tabs.
        refetchOnWindowFocus: false,
        // Don't refetch when a component re-mounts during navigation
        // if the data is still fresh.
        refetchOnMount: false,
      },
      mutations: {
        // Mutations never auto-retry — callers handle errors explicitly.
        retry: 0,
      },
    },
  });
}

let browserQueryClient: QueryClient | undefined;

function getQueryClient() {
  // Server: always make a new client. Browser: reuse one client across renders.
  if (typeof window === "undefined") {
    return makeQueryClient();
  }
  if (!browserQueryClient) {
    browserQueryClient = makeQueryClient();
  }
  return browserQueryClient;
}

export function QueryProvider({ children }: { children: React.ReactNode }) {
  const queryClient = getQueryClient();
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
}
