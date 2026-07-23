import { apiFetch } from "@/lib/api-client";
import type { ChatRequest, ChatResponseData } from "@/types/api";

/** POST /api/v1/chat — the Tutor pipeline. */
export function sendChatMessage(request: ChatRequest): Promise<ChatResponseData> {
  return apiFetch<ChatResponseData>("/chat", { method: "POST", body: request });
}
