/**
 * Centralised environment configuration — the only place `process.env` is
 * read directly.
 *
 * Local dev: points at the local FastAPI server (http://localhost:8000/api/v1).
 * Production: if NEXT_PUBLIC_API_BASE_URL is set to a full Railway URL it is
 * used directly; if it is set to /api/v1 (recommended) requests are proxied
 * through Vercel rewrites (see next.config.js) to Railway — no CORS issues.
 */
export const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1"
).replace(/\/+$/, "");
