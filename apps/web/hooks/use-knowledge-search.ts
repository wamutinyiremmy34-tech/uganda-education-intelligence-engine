"use client";

import { useQuery } from "@tanstack/react-query";

import { searchKnowledge } from "@/services/knowledge-service";
import type { SearchRequest } from "@/types/api";

/** Query wrapper for POST /api/v1/search — disabled until a non-empty query is provided. */
export function useKnowledgeSearch(request: SearchRequest) {
  return useQuery({
    queryKey: ["knowledge-search", request],
    queryFn: () => searchKnowledge(request),
    enabled: request.query.trim().length > 0,
    retry: false,
  });
}
