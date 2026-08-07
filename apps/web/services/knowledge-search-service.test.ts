import { afterEach, describe, expect, it, vi } from "vitest";

import * as apiClient from "@/lib/api-client";
import { semanticSearch } from "./knowledge-search-service";

describe("knowledge-search-service", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("semanticSearch posts to /search/semantic with the request body", async () => {
    const apiFetchSpy = vi.spyOn(apiClient, "apiFetch").mockResolvedValue({ query: "fractions", results: [] });

    await semanticSearch({ query: "fractions", top_k: 5 });

    expect(apiFetchSpy).toHaveBeenCalledWith("/search/semantic", {
      method: "POST",
      body: { query: "fractions", top_k: 5 },
    });
  });
});
