import { apiFetch } from "@/lib/api-client";
import type { KnowledgeAnalyticsResponseData, KnowledgeSettingsResponseData, VectorStatisticsResponseData } from "@/types/api";

/**
 * Knowledge Management Dashboard aggregate views — GET
 * /api/v1/knowledge/vector/statistics, /analytics, /settings. Real,
 * super_administrator-gated (see app/api/v1/knowledge/routes.py).
 */

export function getVectorStatistics(): Promise<VectorStatisticsResponseData> {
  return apiFetch<VectorStatisticsResponseData>("/knowledge/vector/statistics", { method: "GET" });
}

export function getKnowledgeAnalytics(): Promise<KnowledgeAnalyticsResponseData> {
  return apiFetch<KnowledgeAnalyticsResponseData>("/knowledge/analytics", { method: "GET" });
}

export function getKnowledgeSettings(): Promise<KnowledgeSettingsResponseData> {
  return apiFetch<KnowledgeSettingsResponseData>("/knowledge/settings", { method: "GET" });
}
