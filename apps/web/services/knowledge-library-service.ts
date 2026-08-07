import { apiFetch, apiFetchPaginated } from "@/lib/api-client";
import type {
  KnowledgeDeleteResponseData,
  KnowledgeDetailResponseData,
  KnowledgeListItem,
  KnowledgeReindexResponseData,
  KnowledgeUpdateRequest,
  KnowledgeVectorRemoveResponseData,
  PaginationResponse,
} from "@/types/api";

/**
 * Knowledge Library listing/detail/mutation — GET/PATCH/DELETE
 * /api/v1/knowledge, /api/v1/knowledge/{id}, POST /{id}/reindex,
 * DELETE /{id}/vector. Real, super_administrator-gated (see
 * app/api/v1/knowledge/routes.py).
 */

export interface KnowledgeLibraryQuery {
  page?: number;
  pageSize?: number;
  subjectArea?: string | null;
  educationLevel?: string | null;
  gradeOrYear?: string | null;
  topicCode?: string | null;
  curriculumVersionId?: string | null;
  knowledgeType?: string | null;
  search?: string | null;
  sortBy?: "created_at" | "updated_at" | "display_title" | "subject_area" | "grade_or_year";
  sortOrder?: "asc" | "desc";
}

export function listKnowledge(query: KnowledgeLibraryQuery): Promise<PaginationResponse<KnowledgeListItem>> {
  const params = new URLSearchParams();
  if (query.page) params.set("page", String(query.page));
  if (query.pageSize) params.set("page_size", String(query.pageSize));
  if (query.subjectArea) params.set("subject_area", query.subjectArea);
  if (query.educationLevel) params.set("education_level", query.educationLevel);
  if (query.gradeOrYear) params.set("grade_or_year", query.gradeOrYear);
  if (query.topicCode) params.set("topic_code", query.topicCode);
  if (query.curriculumVersionId) params.set("curriculum_version_id", query.curriculumVersionId);
  if (query.knowledgeType) params.set("knowledge_type", query.knowledgeType);
  if (query.search) params.set("search", query.search);
  if (query.sortBy) params.set("sort_by", query.sortBy);
  if (query.sortOrder) params.set("sort_order", query.sortOrder);
  const qs = params.toString();
  return apiFetchPaginated<KnowledgeListItem>(`/knowledge${qs ? `?${qs}` : ""}`, { method: "GET" });
}

export function getKnowledgeDetail(ckoId: string): Promise<KnowledgeDetailResponseData> {
  return apiFetch<KnowledgeDetailResponseData>(`/knowledge/${encodeURIComponent(ckoId)}`, { method: "GET" });
}

export function updateKnowledge(ckoId: string, body: KnowledgeUpdateRequest): Promise<KnowledgeDetailResponseData> {
  return apiFetch<KnowledgeDetailResponseData>(`/knowledge/${encodeURIComponent(ckoId)}`, {
    method: "PATCH",
    body,
  });
}

export function deleteKnowledge(ckoId: string): Promise<KnowledgeDeleteResponseData> {
  return apiFetch<KnowledgeDeleteResponseData>(`/knowledge/${encodeURIComponent(ckoId)}`, { method: "DELETE" });
}

export function reindexKnowledge(ckoId: string): Promise<KnowledgeReindexResponseData> {
  return apiFetch<KnowledgeReindexResponseData>(`/knowledge/${encodeURIComponent(ckoId)}/reindex`, {
    method: "POST",
  });
}

export function removeKnowledgeVector(ckoId: string): Promise<KnowledgeVectorRemoveResponseData> {
  return apiFetch<KnowledgeVectorRemoveResponseData>(`/knowledge/${encodeURIComponent(ckoId)}/vector`, {
    method: "DELETE",
  });
}
