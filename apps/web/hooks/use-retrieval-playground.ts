"use client";

import { useMutation } from "@tanstack/react-query";

import { semanticSearch } from "@/services/knowledge-search-service";
import type { SemanticSearchRequest, SemanticSearchResponseData } from "@/types/api";

export interface RetrievalPlaygroundResult {
  response: SemanticSearchResponseData;
  /** Client-measured round-trip time — the backend response carries no timing field. */
  responseTimeMs: number;
}

/** Mutation wrapper for POST /api/v1/search/semantic, timed client-side. */
export function useRetrievalPlayground() {
  return useMutation<RetrievalPlaygroundResult, Error, SemanticSearchRequest>({
    mutationFn: async (request) => {
      const start = performance.now();
      const response = await semanticSearch(request);
      const responseTimeMs = performance.now() - start;
      return { response, responseTimeMs };
    },
  });
}
