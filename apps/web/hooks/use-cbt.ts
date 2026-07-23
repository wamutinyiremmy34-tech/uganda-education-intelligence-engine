"use client";

import { useMutation } from "@tanstack/react-query";

import { generateCBT, submitCBT } from "@/services/cbt-service";

/** Mutation wrapper for POST /api/v1/cbt/generate. */
export function useGenerateCBT() {
  return useMutation({ mutationFn: generateCBT });
}

/** Mutation wrapper for POST /api/v1/cbt/submit. */
export function useSubmitCBT() {
  return useMutation({ mutationFn: submitCBT });
}
