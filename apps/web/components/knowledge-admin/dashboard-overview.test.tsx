import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { DashboardOverview } from "./dashboard-overview";

const useKnowledgeStatisticsMock = vi.fn();
const useAdminHealthMock = vi.fn();
const useKnowledgeJobsMock = vi.fn();
const useImportHistoryMock = vi.fn();
const useKnowledgeAnalyticsMock = vi.fn();

vi.mock("@/hooks/use-admin-documents", () => ({
  useKnowledgeStatistics: () => useKnowledgeStatisticsMock(),
}));
vi.mock("@/hooks/use-admin-health", () => ({
  useAdminHealth: () => useAdminHealthMock(),
}));
vi.mock("@/hooks/use-knowledge-jobs", () => ({
  useKnowledgeJobs: () => useKnowledgeJobsMock(),
  useImportHistory: () => useImportHistoryMock(),
}));
vi.mock("@/hooks/use-knowledge-admin", () => ({
  useKnowledgeAnalytics: () => useKnowledgeAnalyticsMock(),
}));

const STATS = {
  documents_processed: 10,
  ckos_generated: 42,
  subjects_detected: { mathematics: 20, science: 22 },
  classes_detected: { P5: 42 },
  exact_duplicate_file_groups: 5,
  near_duplicate_ckos_flagged: 0,
  quality_distribution: { total: 0, passed: 0, failed: 0, average_overall_score: 0, average_extraction_score: 0, average_classification_score: 0, average_metadata_score: 0 },
  embedded_count: 40,
  not_yet_embedded_count: 2,
  failed_documents: [{ job_id: "job-1", filename: "bad.pdf", status: "uploaded", errors: ["extraction failed"] }],
};

const ANALYTICS = {
  total_ckos: 42,
  knowledge_growth: [],
  imports_per_day: [{ date: "2026-08-07", count: 3 }],
  subjects_distribution: { mathematics: 20, science: 22 },
  topics_distribution: { fractions: 10, photosynthesis: 5, comprehension: 4, geography: 1 },
  grades_distribution: { P5: 42 },
  knowledge_types_distribution: { published: 42 },
  duplicate_rate: 0.1,
  embedding_success_rate: 0.95,
  repository_size_bytes: 1024,
  average_retrieval_count: null,
  average_confidence: null,
};

function setDefaultMocks() {
  useKnowledgeStatisticsMock.mockReturnValue({ data: STATS, isLoading: false, isError: false });
  useAdminHealthMock.mockReturnValue({ data: { status: "healthy", version: "1.0.0", environment: "test" }, isLoading: false, isError: false });
  useKnowledgeJobsMock.mockReturnValue({ data: { jobs: [], total: 0 }, isLoading: false });
  useImportHistoryMock.mockReturnValue({
    data: { success: true, data: [], pagination: { page: 1, page_size: 1, total_items: 7, total_pages: 7 } },
    isLoading: false,
    isError: false,
  });
  useKnowledgeAnalyticsMock.mockReturnValue({ data: ANALYTICS, isLoading: false, isError: false });
}

describe("DashboardOverview", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders real stats from GET /knowledge/statistics", () => {
    setDefaultMocks();

    render(<DashboardOverview />);

    expect(screen.getByText("42")).toBeInTheDocument(); // Total CKOs
    expect(screen.getByText("2")).toBeInTheDocument(); // Total Subjects
  });

  it("renders real topic/import counts from GET /knowledge/analytics and /knowledge/import-history", () => {
    setDefaultMocks();

    render(<DashboardOverview />);

    expect(screen.getByText("Total Topics")).toBeInTheDocument();
    expect(screen.getByText("7")).toBeInTheDocument(); // Total Imports (pagination.total_items)
    expect(screen.getByText("3")).toBeInTheDocument(); // Imports Today
  });

  it("shows an 'Unreachable' badge when statistics fail to load, not a stale/fake value", () => {
    useKnowledgeStatisticsMock.mockReturnValue({ data: undefined, isLoading: false, isError: true });
    useAdminHealthMock.mockReturnValue({ data: undefined, isLoading: false, isError: true });
    useKnowledgeJobsMock.mockReturnValue({ data: { jobs: [], total: 0 }, isLoading: false });
    useImportHistoryMock.mockReturnValue({ data: undefined, isLoading: false, isError: true });
    useKnowledgeAnalyticsMock.mockReturnValue({ data: undefined, isLoading: false, isError: true });

    render(<DashboardOverview />);

    expect(screen.getAllByText("Unreachable").length).toBeGreaterThan(0);
  });
});
