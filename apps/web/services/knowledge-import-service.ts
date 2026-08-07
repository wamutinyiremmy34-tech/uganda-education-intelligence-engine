import { apiFetch, apiFetchPaginated, apiFetchUpload } from "@/lib/api-client";
import type {
  AcquisitionJobData,
  ImportJobRecordData,
  ImportReportData,
  KnowledgeJobListResponseData,
  PaginationResponse,
} from "@/types/api";

/**
 * Bulk JSON Import Engine + acquisition-job history —
 * POST /api/v1/knowledge/import-json (super-administrator-only), and
 * GET /api/v1/knowledge/jobs(/{id}), POST /api/v1/knowledge/jobs/{id}/retry
 * (administrator-or-above). All real, backed by
 * app.knowledge.bulk_import / app.acquisition on the backend.
 */

/**
 * Bulk-import one or more already-generated CKO JSON files, or a single
 * ZIP archive of them (the backend dispatches on the upload shape: exactly
 * one `.zip` file uses the ZIP path, otherwise every file must be `.json`).
 * A longer timeout than the client default (60s) is used since embedding a
 * large batch can legitimately take longer than a typical request.
 */
export function importJson(files: File[]): Promise<ImportReportData> {
  const formData = new FormData();
  for (const file of files) {
    formData.append("files", file);
  }
  return apiFetchUpload<ImportReportData>("/knowledge/import-json", formData, {
    method: "POST",
    timeoutMs: 180_000,
  });
}

export function getKnowledgeJobs(status?: string): Promise<KnowledgeJobListResponseData> {
  const query = status ? `?status=${encodeURIComponent(status)}` : "";
  return apiFetch<KnowledgeJobListResponseData>(`/knowledge/jobs${query}`, { method: "GET" });
}

export function getKnowledgeJob(jobId: string): Promise<AcquisitionJobData> {
  return apiFetch<AcquisitionJobData>(`/knowledge/jobs/${encodeURIComponent(jobId)}`, { method: "GET" });
}

export function retryKnowledgeJob(jobId: string): Promise<AcquisitionJobData> {
  return apiFetch<AcquisitionJobData>(`/knowledge/jobs/${encodeURIComponent(jobId)}/retry`, { method: "POST" });
}

/** Persisted bulk-import run history — GET /api/v1/knowledge/import-history. */
export function listImportHistory(page = 1, pageSize = 20): Promise<PaginationResponse<ImportJobRecordData>> {
  return apiFetchPaginated<ImportJobRecordData>(`/knowledge/import-history?page=${page}&page_size=${pageSize}`, {
    method: "GET",
  });
}

export function getImportHistoryItem(importJobId: string): Promise<ImportJobRecordData> {
  return apiFetch<ImportJobRecordData>(`/knowledge/import-history/${encodeURIComponent(importJobId)}`, {
    method: "GET",
  });
}
