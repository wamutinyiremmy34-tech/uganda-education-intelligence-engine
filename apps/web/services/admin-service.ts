import { apiFetch, apiFetchUpload } from "@/lib/api-client";
import type {
  KnowledgeProcessResponseData,
  KnowledgeStatisticsResponseData,
  KnowledgeUploadResponseData,
} from "@/types/api";

/**
 * Document ingestion + admin statistics — POST /api/v1/knowledge/upload,
 * POST /api/v1/knowledge/process, GET /api/v1/knowledge/statistics. All
 * real, backed by `app.acquisition.AcquisitionService` (see
 * app/api/v1/knowledge/routes.py). `/process` auto-approves and
 * auto-embeds a document once its quality gate passes — a 200 response
 * can still carry `errors`/`warnings` for a document that failed
 * partway through the pipeline or was flagged as a near-duplicate; it is
 * not exclusively a success signal.
 */

export function uploadDocument(file: File): Promise<KnowledgeUploadResponseData> {
  const formData = new FormData();
  formData.append("file", file);
  return apiFetchUpload<KnowledgeUploadResponseData>("/knowledge/upload", formData, { method: "POST" });
}

export function processDocument(documentId: string): Promise<KnowledgeProcessResponseData> {
  return apiFetch<KnowledgeProcessResponseData>("/knowledge/process", {
    method: "POST",
    body: { document_id: documentId },
  });
}

export function getKnowledgeStatistics(): Promise<KnowledgeStatisticsResponseData> {
  return apiFetch<KnowledgeStatisticsResponseData>("/knowledge/statistics", { method: "GET" });
}
