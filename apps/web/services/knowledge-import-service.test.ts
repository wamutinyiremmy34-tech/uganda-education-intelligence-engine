import { afterEach, describe, expect, it, vi } from "vitest";

import * as apiClient from "@/lib/api-client";
import { getKnowledgeJob, getKnowledgeJobs, importJson, retryKnowledgeJob } from "./knowledge-import-service";

describe("knowledge-import-service", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("importJson posts every file under the 'files' field with an extended timeout", async () => {
    const apiFetchUploadSpy = vi.spyOn(apiClient, "apiFetchUpload").mockResolvedValue({
      success: true,
      total_files: 1,
      imported: 1,
      duplicates: 0,
      invalid: 0,
      embedding_failures: 0,
      indexing_failures: 0,
      database_failures: 0,
      duration_seconds: 1,
      average_processing_time_seconds: 1,
      imported_cko_ids: ["cko-1"],
      items: [],
    });

    const file = new File(["{}"], "a.json", { type: "application/json" });
    await importJson([file]);

    expect(apiFetchUploadSpy).toHaveBeenCalledTimes(1);
    const [path, formData, options] = apiFetchUploadSpy.mock.calls[0]!;
    expect(path).toBe("/knowledge/import-json");
    expect(formData.getAll("files")).toEqual([file]);
    expect(options).toMatchObject({ method: "POST", timeoutMs: 180_000 });
  });

  it("getKnowledgeJobs requests GET /knowledge/jobs without a status filter by default", async () => {
    const apiFetchSpy = vi.spyOn(apiClient, "apiFetch").mockResolvedValue({ jobs: [], total: 0 });

    await getKnowledgeJobs();

    expect(apiFetchSpy).toHaveBeenCalledWith("/knowledge/jobs", { method: "GET" });
  });

  it("getKnowledgeJobs appends a status query param when given", async () => {
    const apiFetchSpy = vi.spyOn(apiClient, "apiFetch").mockResolvedValue({ jobs: [], total: 0 });

    await getKnowledgeJobs("embedded");

    expect(apiFetchSpy).toHaveBeenCalledWith("/knowledge/jobs?status=embedded", { method: "GET" });
  });

  it("getKnowledgeJob requests the single-job endpoint", async () => {
    const apiFetchSpy = vi.spyOn(apiClient, "apiFetch").mockResolvedValue({});

    await getKnowledgeJob("job-123");

    expect(apiFetchSpy).toHaveBeenCalledWith("/knowledge/jobs/job-123", { method: "GET" });
  });

  it("retryKnowledgeJob posts to the retry endpoint", async () => {
    const apiFetchSpy = vi.spyOn(apiClient, "apiFetch").mockResolvedValue({});

    await retryKnowledgeJob("job-123");

    expect(apiFetchSpy).toHaveBeenCalledWith("/knowledge/jobs/job-123/retry", { method: "POST" });
  });
});
