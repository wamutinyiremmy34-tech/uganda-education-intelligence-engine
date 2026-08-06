import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";

import type { ConversationTurn } from "@/types/api";

/**
 * Per-user conversation history — persisted so a reload doesn't lose the chat.
 *
 * Isolation guarantee
 * -------------------
 * Each user's chat is stored under a key that includes their user ID:
 *   localStorage["ueie-conversation:<userId>"]
 *
 * The active key is set once when the store is first used on the client.
 * When a different user logs in, `initForUser(userId)` must be called —
 * this switches the storage key and rehydrates from that user's own data,
 * so User B never sees User A's conversation.
 *
 * `initForUser` is called automatically by the user store on every
 * successful login and register.  On page reload, `require-auth.tsx`
 * calls it once hydration completes.
 */

interface ConversationState {
  turns: ConversationTurn[];
  conversationId: string;
  /** The user ID this store is currently scoped to. */
  _userId: string | null;

  addTurn: (turn: ConversationTurn) => void;
  updateTurn: (id: string, patch: Partial<ConversationTurn>) => void;
  removeTurn: (id: string) => void;
  clear: () => void;
  /**
   * Switch the store to a different user's isolated conversation history.
   * Safe to call multiple times — idempotent when userId hasn't changed.
   */
  initForUser: (userId: string) => void;
}

function newConversationId(): string {
  return crypto.randomUUID();
}

/** Build the localStorage key for a given user. */
function storageKey(userId: string): string {
  return `ueie-conversation:${userId}`;
}

/** Read a user's saved conversation from localStorage (or return null). */
function readFromStorage(userId: string): Pick<ConversationState, "turns" | "conversationId"> | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(storageKey(userId));
    if (!raw) return null;
    const parsed = JSON.parse(raw) as { state?: { turns?: unknown; conversationId?: unknown } };
    const state = parsed?.state;
    if (!state) return null;
    return {
      turns: Array.isArray(state.turns) ? (state.turns as ConversationTurn[]) : [],
      conversationId:
        typeof state.conversationId === "string" ? state.conversationId : newConversationId(),
    };
  } catch {
    return null;
  }
}

export const useConversationStore = create<ConversationState>()(
  persist(
    (set, get) => ({
      turns: [],
      conversationId: newConversationId(),
      _userId: null,

      addTurn: (turn) => set((state) => ({ turns: [...state.turns, turn] })),

      updateTurn: (id, patch) =>
        set((state) => ({
          turns: state.turns.map((turn) => (turn.id === id ? { ...turn, ...patch } : turn)),
        })),

      removeTurn: (id) =>
        set((state) => ({ turns: state.turns.filter((turn) => turn.id !== id) })),

      clear: () => set({ turns: [], conversationId: newConversationId() }),

      initForUser: (userId: string) => {
        // Already initialised for this user — nothing to do.
        if (get()._userId === userId) return;

        // Load this user's saved history (or start fresh).
        const saved = readFromStorage(userId);
        set({
          _userId: userId,
          turns: saved?.turns ?? [],
          conversationId: saved?.conversationId ?? newConversationId(),
        });
      },
    }),
    {
      // The persist name is overridden dynamically per-user in initForUser,
      // but we still need a fallback key for the initial anonymous state so
      // the middleware doesn't throw on SSR.  The anonymous state is never
      // shown to a logged-in user — initForUser replaces it immediately.
      name: "ueie-conversation:anonymous",
      storage: createJSONStorage(() => localStorage),
      // Only persist the chat data, not the userId sentinel.
      partialize: (state) => ({
        turns: state.turns,
        conversationId: state.conversationId,
      }),
    },
  ),
);

/**
 * Call this after every login and register so the conversation store
 * switches to the correct per-user storage key.
 *
 * `useConversationStore.persist.setOptions` updates the key the zustand
 * persist middleware writes to, then `rehydrate()` loads that user's data.
 */
export function switchConversationUser(userId: string): void {
  const store = useConversationStore;
  const key = storageKey(userId);

  // Tell the persist middleware to use the user-specific key going forward.
  store.persist.setOptions({ name: key });

  // Load that user's data from localStorage (or start clean if first-time).
  store.persist.rehydrate();
}
