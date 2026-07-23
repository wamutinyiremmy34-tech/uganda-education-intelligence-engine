import { create } from "zustand";
import { persist } from "zustand/middleware";

import type { CBTSubmitResponseData } from "@/types/api";
import type { SubjectArea } from "@/types/curriculum";

/** A locally-remembered record of one completed, marked CBT — powers the dashboard's progress cards. */
export interface CBTHistoryEntry {
  cbtId: string;
  subjectArea: SubjectArea;
  completedAt: string;
  result: CBTSubmitResponseData;
}

interface CBTHistoryState {
  history: CBTHistoryEntry[];
  recordResult: (entry: CBTHistoryEntry) => void;
}

export const useCBTHistoryStore = create<CBTHistoryState>()(
  persist(
    (set) => ({
      history: [],
      recordResult: (entry) => set((state) => ({ history: [...state.history, entry] })),
    }),
    { name: "ueie-cbt-history" },
  ),
);
