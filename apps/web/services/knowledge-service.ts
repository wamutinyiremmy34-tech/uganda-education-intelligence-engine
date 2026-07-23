import { apiFetch } from "@/lib/api-client";
import type { SearchRequest, SearchResponseData } from "@/types/api";

/**
 * POST /api/v1/search — keyword/metadata knowledge repository search.
 *
 * The backend route is contract-only today (returns 501 — see
 * app/api/v1/search/README.md); this function calls the real, documented
 * contract regardless, so the Knowledge page starts working the moment
 * that route is implemented, with no frontend change required. Until
 * then, callers see a normal `ApiError` with status 501, handled the same
 * way as any other API error (see `hooks/use-knowledge-search.ts`).
 */
export function searchKnowledge(request: SearchRequest): Promise<SearchResponseData> {
  return apiFetch<SearchResponseData>("/search", { method: "POST", body: request });
}
