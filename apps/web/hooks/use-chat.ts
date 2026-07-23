"use client";

import { useMutation } from "@tanstack/react-query";

import { sendChatMessage } from "@/services/chat-service";

/** Mutation wrapper for POST /api/v1/chat. */
export function useSendChatMessage() {
  return useMutation({
    mutationFn: sendChatMessage,
  });
}
