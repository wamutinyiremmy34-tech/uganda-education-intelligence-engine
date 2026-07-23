import { create } from "zustand";
import { persist } from "zustand/middleware";

import type { SubjectArea } from "@/types/curriculum";

/**
 * The learner's current "learning session" — a lightweight, client-side
 * notion of "what am I studying right now" for the dashboard's "Learning
 * session" / "Continue learning" cards. Distinct from the backend's own
 * `LearningSession` concept (app.learning) — no session API is wired to
 * the frontend yet, so this tracks only what the UI itself needs.
 */

interface RecentSubjectEntry {
  subjectArea: SubjectArea;
  lastVisitedAt: string;
}

interface SessionState {
  sessionStartedAt: string | null;
  activeSubject: SubjectArea | null;
  recentSubjects: RecentSubjectEntry[];
  startSession: (subject: SubjectArea | null) => void;
  endSession: () => void;
  visitSubject: (subject: SubjectArea) => void;
}

const MAX_RECENT_SUBJECTS = 5;

export const useSessionStore = create<SessionState>()(
  persist(
    (set) => ({
      sessionStartedAt: null,
      activeSubject: null,
      recentSubjects: [],
      startSession: (subject) => set({ sessionStartedAt: new Date().toISOString(), activeSubject: subject }),
      endSession: () => set({ sessionStartedAt: null, activeSubject: null }),
      visitSubject: (subject) =>
        set((state) => {
          const withoutSubject = state.recentSubjects.filter((entry) => entry.subjectArea !== subject);
          const updated = [{ subjectArea: subject, lastVisitedAt: new Date().toISOString() }, ...withoutSubject];
          return { recentSubjects: updated.slice(0, MAX_RECENT_SUBJECTS) };
        }),
    }),
    { name: "ueie-session" },
  ),
);
