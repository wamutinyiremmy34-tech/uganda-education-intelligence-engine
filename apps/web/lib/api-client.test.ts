import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { apiFetch, ApiError } from "./api-client";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("apiFetch", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it("unwraps the SuccessResponse envelope's data field", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(jsonResponse({ success: true, data: { answer: "42" } }));

    const result = await apiFetch<{ answer: string }>("/chat", { method: "POST", body: { text: "hi" } });

    expect(result).toEqual({ answer: "42" });
  });

  it("sends a JSON-encoded body with the correct headers", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(jsonResponse({ success: true, data: {} }));

    await apiFetch("/chat", { method: "POST", body: { text: "hi" } });

    const [, init] = vi.mocked(fetch).mock.calls[0]!;
    expect(init?.body).toBe(JSON.stringify({ text: "hi" }));
    expect((init?.headers as Record<string, string>)["Content-Type"]).toBe("application/json");
  });

  it("throws an ApiError with the backend's error code/message on a non-2xx response", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      jsonResponse({ error: { code: "http_400", message: "topic_code requires subject_area", details: null } }, 400),
    );

    await expect(apiFetch("/chat", { method: "POST", body: {}, retries: 0 })).rejects.toMatchObject({
      status: 400,
      code: "http_400",
      message: "topic_code requires subject_area",
    });
  });

  it("retries a retryable failure (502) and succeeds on a later attempt", async () => {
    vi.mocked(fetch)
      .mockResolvedValueOnce(jsonResponse({ error: { code: "http_502", message: "bad gateway", details: null } }, 502))
      .mockResolvedValueOnce(jsonResponse({ success: true, data: { ok: true } }));

    const result = await apiFetch<{ ok: boolean }>("/chat", { method: "POST", body: {}, retries: 1, retryDelayMs: 1 });

    expect(result).toEqual({ ok: true });
    expect(fetch).toHaveBeenCalledTimes(2);
  });

  it("does not retry a non-retryable failure (400)", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      jsonResponse({ error: { code: "http_400", message: "bad request", details: null } }, 400),
    );

    await expect(apiFetch("/chat", { method: "POST", body: {}, retries: 2 })).rejects.toThrow(ApiError);
    expect(fetch).toHaveBeenCalledTimes(1);
  });

  it("wraps a network failure (fetch rejects) into an ApiError after exhausting retries", async () => {
    vi.mocked(fetch).mockRejectedValue(new TypeError("Failed to fetch"));

    await expect(apiFetch("/chat", { method: "POST", body: {}, retries: 0 })).rejects.toMatchObject({
      status: 0,
      code: "network_error",
    });
  });
});
