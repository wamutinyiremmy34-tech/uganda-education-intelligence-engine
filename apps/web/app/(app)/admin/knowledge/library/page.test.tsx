import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import KnowledgeLibraryPage from "./page";
import { ApiError } from "@/lib/api-client";

const useKnowledgeLibraryMock = vi.fn();
vi.mock("@/hooks/use-knowledge-library", () => ({
  useKnowledgeLibrary: (query: unknown) => useKnowledgeLibraryMock(query),
}));

describe("KnowledgeLibraryPage", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("shows the error message when the query fails", () => {
    useKnowledgeLibraryMock.mockReturnValue({
      data: undefined,
      error: new ApiError(500, "internal_server_error", "Something went wrong."),
      isLoading: false,
      isError: true,
    });

    render(<KnowledgeLibraryPage />);

    expect(screen.getByText("Something went wrong.")).toBeInTheDocument();
  });

  it("renders the table once real paginated data is returned", () => {
    useKnowledgeLibraryMock.mockReturnValue({
      data: {
        success: true,
        data: [
          {
            cko_id: "cko-mth-p5-001",
            display_title: "Fractions",
            subject_area: "mathematics",
            education_level: "primary",
            grade_or_year: "P5",
            topic_name: "Fractions & Decimals",
            status: "published",
            tags: [],
            is_verified: true,
            curriculum_version_id: null,
            created_at: "2026-08-01T00:00:00Z",
            updated_at: "2026-08-01T00:00:00Z",
          },
        ],
        pagination: { page: 1, page_size: 20, total_items: 1, total_pages: 1 },
      },
      error: null,
      isLoading: false,
      isError: false,
    });

    render(<KnowledgeLibraryPage />);

    expect(screen.getByText("cko-mth-p5-001")).toBeInTheDocument();
    expect(screen.getByText("Fractions")).toBeInTheDocument();
  });

  it("passes search input through to the query hook", async () => {
    useKnowledgeLibraryMock.mockReturnValue({ data: undefined, error: null, isLoading: true, isError: false });
    render(<KnowledgeLibraryPage />);

    await userEvent.type(screen.getByPlaceholderText(/search by keyword/i), "fractions");

    expect(useKnowledgeLibraryMock).toHaveBeenLastCalledWith(expect.objectContaining({ search: "fractions" }));
  });
});
