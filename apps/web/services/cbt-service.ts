import { apiFetch } from "@/lib/api-client";
import type { CBTGenerateRequest, CBTGenerateResponseData, CBTSubmitRequest, CBTSubmitResponseData } from "@/types/api";

/** POST /api/v1/cbt/generate — the CBT Skill's question generation. */
export function generateCBT(request: CBTGenerateRequest): Promise<CBTGenerateResponseData> {
  return apiFetch<CBTGenerateResponseData>("/cbt/generate", { method: "POST", body: request });
}

/** POST /api/v1/cbt/submit — deterministic automatic marking. */
export function submitCBT(request: CBTSubmitRequest): Promise<CBTSubmitResponseData> {
  return apiFetch<CBTSubmitResponseData>("/cbt/submit", { method: "POST", body: request });
}
