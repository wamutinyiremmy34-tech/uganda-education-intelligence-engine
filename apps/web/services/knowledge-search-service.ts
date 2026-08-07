import { apiFetch } from "@/lib/api-client";
import type { SemanticSearchRequest, SemanticSearchResponseData } from "@/types/api";

/**
 * Semantic (embedding-based) curriculum search — POST /api/v1/search/semantic.
 * Real (unlike POST /api/v1/search, still a 501 stub — see knowledge-service.ts).
 * Used by the Retrieval Playground to inspect exactly what the RAG pipeline
 * returns before the LLM generates an answer.
 */
export function semanticSearch(request: SemanticSearchRequest): Promise<SemanticSearchResponseData> {
  return apiFetch<SemanticSearchResponseData>("/search/semantic", {
    method: "POST",
    body: request,
  });
}
