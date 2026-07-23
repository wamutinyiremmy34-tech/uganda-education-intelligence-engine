import { apiFetch } from "@/lib/api-client";

/** GET /api/v1/admin/health — the one real endpoint under /admin today (see app/api/v1/admin/routes.py). */
export interface AdminHealthData {
  status: string;
  version: string;
  environment: string;
}

export function getAdminHealth(): Promise<AdminHealthData> {
  return apiFetch<AdminHealthData>("/admin/health", { method: "GET" });
}
