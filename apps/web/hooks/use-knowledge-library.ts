"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  deleteKnowledge,
  getKnowledgeDetail,
  listKnowledge,
  reindexKnowledge,
  removeKnowledgeVector,
  updateKnowledge,
  type KnowledgeLibraryQuery,
} from "@/services/knowledge-library-service";

/** Query wrapper for GET /api/v1/knowledge — the Knowledge Library table's data source. */
export function useKnowledgeLibrary(query: KnowledgeLibraryQuery) {
  return useQuery({
    queryKey: ["knowledge-library", query],
    queryFn: () => listKnowledge(query),
  });
}

/** Query wrapper for GET /api/v1/knowledge/{id} — the Knowledge Detail page's data source. */
export function useKnowledgeDetail(ckoId: string | null) {
  return useQuery({
    queryKey: ["knowledge-detail", ckoId],
    queryFn: () => getKnowledgeDetail(ckoId as string),
    enabled: ckoId !== null,
  });
}

/** Mutation wrapper for PATCH /api/v1/knowledge/{id}. */
export function useUpdateKnowledge(ckoId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: Parameters<typeof updateKnowledge>[1]) => updateKnowledge(ckoId, body),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["knowledge-detail", ckoId] });
      void queryClient.invalidateQueries({ queryKey: ["knowledge-library"] });
    },
  });
}

/** Mutation wrapper for DELETE /api/v1/knowledge/{id}. */
export function useDeleteKnowledge() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: deleteKnowledge,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["knowledge-library"] });
    },
  });
}

/** Mutation wrapper for POST /api/v1/knowledge/{id}/reindex. */
export function useReindexKnowledge(ckoId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => reindexKnowledge(ckoId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["knowledge-detail", ckoId] });
      void queryClient.invalidateQueries({ queryKey: ["vector-statistics"] });
    },
  });
}

/** Mutation wrapper for DELETE /api/v1/knowledge/{id}/vector. */
export function useRemoveKnowledgeVector(ckoId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => removeKnowledgeVector(ckoId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["knowledge-detail", ckoId] });
      void queryClient.invalidateQueries({ queryKey: ["vector-statistics"] });
    },
  });
}
