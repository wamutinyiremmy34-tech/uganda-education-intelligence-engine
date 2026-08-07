"use client";

import { useMutation } from "@tanstack/react-query";

import { importJson } from "@/services/knowledge-import-service";

/** Mutation wrapper for POST /api/v1/knowledge/import-json. */
export function useBulkImport() {
  return useMutation({ mutationFn: importJson });
}
