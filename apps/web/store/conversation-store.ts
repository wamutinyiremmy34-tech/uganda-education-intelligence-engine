import { create } from "zustand";
import { persist } from "zustand/middleware";

import type { ConversationTurn } from "@/types/api";

/** The Tutor page's conversation history — persisted so a reload doesn't lose the chat. */

interface ConversationState {
  turns: ConversationTurn[];
  conversationId: string;
  addTurn: (turn: ConversationTurn) => void;
  updateTurn: (id: string, patch: Partial<ConversationTurn>) => void;
  removeTurn: (id: string) => void;
  clear: () => void;
}

function newConversationId(): string {
  return crypto.randomUUID();
}

export const useConversationStore = create<ConversationState>()(
  persist(
    (set) => ({
      turns: [],
      conversationId: newConversationId(),
      addTurn: (turn) => set((state) => ({ turns: [...state.turns, turn] })),
      updateTurn: (id, patch) =>
        set((state) => ({
          turns: state.turns.map((turn) => (turn.id === id ? { ...turn, ...patch } : turn)),
        })),
      removeTurn: (id) => set((state) => ({ turns: state.turns.filter((turn) => turn.id !== id) })),
      clear: () => set({ turns: [], conversationId: newConversationId() }),
    }),
    { name: "ueie-conversation" },
  ),
);
