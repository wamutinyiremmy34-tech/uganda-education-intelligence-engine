import { afterEach, describe, expect, it, vi } from "vitest";

import * as apiClient from "@/lib/api-client";
import { generateCBT, submitCBT } from "./cbt-service";

describe("cbt-service", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("generateCBT posts to /cbt/generate with the request body", async () => {
    const apiFetchSpy = vi.spyOn(apiClient, "apiFetch").mockResolvedValue({
      cbt_id: "abc",
      subject_area: "mathematics",
      topic_code: null,
      questions: [],
      total_marks: 0,
      metadata: {},
    });

    await generateCBT({ subject_area: "mathematics", num_questions: 5 });

    expect(apiFetchSpy).toHaveBeenCalledWith(
      "/cbt/generate",
      expect.objectContaining({ method: "POST", body: { subject_area: "mathematics", num_questions: 5 } }),
    );
  });

  it("submitCBT posts to /cbt/submit with the request body", async () => {
    const apiFetchSpy = vi.spyOn(apiClient, "apiFetch").mockResolvedValue({
      cbt_id: "abc",
      total_marks_awarded: 1,
      total_marks_possible: 2,
      score_percentage: 50,
      results: [],
    });

    const request = { cbt_id: "abc", answers: [{ question_id: "q1", submitted_answer: "42" }] };
    await submitCBT(request);

    expect(apiFetchSpy).toHaveBeenCalledWith("/cbt/submit", expect.objectContaining({ method: "POST", body: request }));
  });
});
