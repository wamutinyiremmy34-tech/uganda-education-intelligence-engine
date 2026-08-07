"use client";

import { useQuery } from "@tanstack/react-query";

import { getKnowledgeAnalytics, getKnowledgeSettings, getVectorStatistics } from "@/services/knowledge-admin-service";

/** Query wrapper for GET /api/v1/knowledge/vector/statistics. */
export function useVectorStatistics() {
  return useQuery({
    queryKey: ["vector-statistics"],
    queryFn: getVectorStatistics,
  });
}

/** Query wrapper for GET /api/v1/knowledge/analytics. */
export function useKnowledgeAnalytics() {
  return useQuery({
    queryKey: ["knowledge-analytics"],
    queryFn: getKnowledgeAnalytics,
  });
}

/** Query wrapper for GET /api/v1/knowledge/settings. */
export function useKnowledgeSettings() {
  return useQuery({
    queryKey: ["knowledge-settings"],
    queryFn: getKnowledgeSettings,
  });
}
