import { create } from "zustand";

/**
 * Local-only tracking of documents an admin has selected to upload in
 * this browser session. Not persisted (uploads aren't resumable across
 * reloads) — `status` here is a client-side view derived from the real
 * `POST /api/v1/knowledge/upload`/`/process` responses (see
 * `services/admin-service.ts`), not the backend's own `AcquisitionJob.status`
 * enum; for the full job history/detail, see `GET /api/v1/knowledge/jobs`.
 */

export type DocumentStatus = "uploading" | "uploaded" | "processing" | "completed" | "failed";

export interface TrackedDocument {
  id: string;
  filename: string;
  sizeBytes: number;
  status: DocumentStatus;
  errorMessage?: string;
  qualityScore?: number;
  isDuplicate?: boolean;
  ckoCount?: number;
}

interface AdminDocumentsState {
  documents: TrackedDocument[];
  addDocument: (doc: TrackedDocument) => void;
  updateDocument: (id: string, patch: Partial<TrackedDocument>) => void;
}

export const useAdminDocumentsStore = create<AdminDocumentsState>()((set) => ({
  documents: [],
  addDocument: (doc) => set((state) => ({ documents: [doc, ...state.documents] })),
  updateDocument: (id, patch) =>
    set((state) => ({
      documents: state.documents.map((doc) => (doc.id === id ? { ...doc, ...patch } : doc)),
    })),
}));
