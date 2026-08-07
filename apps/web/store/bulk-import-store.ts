import { create } from "zustand";

import type { ImportReportData } from "@/types/api";

/**
 * Local-only state for the Bulk Import page: the file queue an admin has
 * staged before uploading, and a session history of completed
 * `ImportReport`s. Not persisted (mirrors `store/admin-documents-store.ts`'s
 * ephemeral pattern) — this is also the de-facto "history" for bulk-JSON
 * import runs, since the backend does not persist them anywhere (unlike
 * document-processing acquisition jobs — see `hooks/use-knowledge-jobs.ts`
 * for that separate, persisted data source, shown alongside this one on
 * the Import History page).
 */

export interface QueuedFile {
  id: string;
  file: File;
  /** Client-side validation problem (e.g. wrong extension) — blocks upload until removed. */
  validationError?: string;
}

export interface ImportRunRecord {
  id: string;
  /** When the run completed, client-side (the backend does not timestamp bulk-import runs). */
  completedAt: string;
  /** A short human label for the run — the source filename(s), truncated. */
  label: string;
  report: ImportReportData;
}

interface BulkImportState {
  queue: QueuedFile[];
  history: ImportRunRecord[];
  addFiles: (files: File[]) => void;
  removeFile: (id: string) => void;
  clearQueue: () => void;
  addHistoryEntry: (label: string, report: ImportReportData) => void;
}

const ACCEPTED_EXTENSIONS = [".json", ".zip"];

export function validateQueuedFile(file: File): string | undefined {
  const lower = file.name.toLowerCase();
  if (!ACCEPTED_EXTENSIONS.some((ext) => lower.endsWith(ext))) {
    return "Only .json files, or a single .zip archive, are accepted.";
  }
  return undefined;
}

export function labelForFiles(files: File[]): string {
  if (files.length === 0) return "Import";
  if (files.length === 1) return files[0]!.name;
  return `${files[0]!.name} + ${files.length - 1} more`;
}

export const useBulkImportStore = create<BulkImportState>()((set) => ({
  queue: [],
  history: [],
  addFiles: (files) =>
    set((state) => ({
      queue: [
        ...state.queue,
        ...files.map((file) => ({
          id: crypto.randomUUID(),
          file,
          validationError: validateQueuedFile(file),
        })),
      ],
    })),
  removeFile: (id) => set((state) => ({ queue: state.queue.filter((entry) => entry.id !== id) })),
  clearQueue: () => set({ queue: [] }),
  addHistoryEntry: (label, report) =>
    set((state) => ({
      history: [
        { id: crypto.randomUUID(), completedAt: new Date().toISOString(), label, report },
        ...state.history,
      ],
    })),
}));
