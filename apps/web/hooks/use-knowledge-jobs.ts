"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { getKnowledgeJob, getKnowledgeJobs, listImportHistory, retryKnowledgeJob } from "@/services/knowledge-import-service";

/** Query wrapper for GET /api/v1/knowledge/jobs — the Import History table's data source. */
export function useKnowledgeJobs(status?: string) {
  return useQuery({
    queryKey: ["knowledge-jobs", status ?? "all"],
    queryFn: () => getKnowledgeJobs(status),
  });
}

/** Query wrapper for GET /api/v1/knowledge/jobs/{id}. */
export function useKnowledgeJob(jobId: string | null) {
  return useQuery({
    queryKey: ["knowledge-job", jobId],
    queryFn: () => getKnowledgeJob(jobId as string),
    enabled: jobId !== null,
  });
}

/** Query wrapper for GET /api/v1/knowledge/import-history — the persisted Bulk Import history table's data source. */
export function useImportHistory(page = 1, pageSize = 20) {
  return useQuery({
    queryKey: ["import-history", page, pageSize],
    queryFn: () => listImportHistory(page, pageSize),
  });
}

/** Mutation wrapper for POST /api/v1/knowledge/jobs/{id}/retry. */
export function useRetryKnowledgeJob() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: retryKnowledgeJob,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["knowledge-jobs"] });
    },
  });
}
