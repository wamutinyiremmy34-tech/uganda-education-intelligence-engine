"use client";

import { useMutation, useQuery } from "@tanstack/react-query";

import { getKnowledgeStatistics, processDocument, uploadDocument } from "@/services/admin-service";

/** Mutation wrapper for POST /api/v1/knowledge/upload. */
export function useUploadDocument() {
  return useMutation({ mutationFn: uploadDocument });
}

/** Mutation wrapper for POST /api/v1/knowledge/process. */
export function useProcessDocument() {
  return useMutation({ mutationFn: processDocument });
}

/** Query wrapper for GET /api/v1/knowledge/statistics. */
export function useKnowledgeStatistics() {
  return useQuery({
    queryKey: ["knowledge-statistics"],
    queryFn: getKnowledgeStatistics,
    retry: false,
  });
}
