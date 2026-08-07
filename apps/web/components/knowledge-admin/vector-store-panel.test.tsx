import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { VectorStorePanel } from "./vector-store-panel";

const useVectorStatisticsMock = vi.fn();

vi.mock("@/hooks/use-knowledge-admin", () => ({ useVectorStatistics: () => useVectorStatisticsMock() }));

describe("VectorStorePanel", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("shows the real embedding model/collection configuration and live health", () => {
    useVectorStatisticsMock.mockReturnValue({
      data: {
        collection_name: "canonical_knowledge_objects",
        embedding_model: "BAAI/bge-small-en-v1.5",
        dimensions: 384,
        vector_count: 40,
        repository_count: 42,
        disk_usage_bytes: 1024,
        healthy: true,
        last_indexed_at: null,
      },
      isLoading: false,
      isError: false,
      error: null,
      refetch: vi.fn(),
    });

    render(<VectorStorePanel />);

    expect(screen.getByText("canonical_knowledge_objects")).toBeInTheDocument();
    expect(screen.getByText("BAAI/bge-small-en-v1.5")).toBeInTheDocument();
    expect(screen.getByText("40")).toBeInTheDocument();
  });

  it("disables maintenance actions with no bulk backend route to call", () => {
    useVectorStatisticsMock.mockReturnValue({
      data: undefined,
      isLoading: false,
      isError: true,
      error: null,
      refetch: vi.fn(),
    });

    render(<VectorStorePanel />);

    expect(screen.getByRole("button", { name: /reindex all/i })).toBeDisabled();
    expect(screen.getByRole("button", { name: /remove deleted vectors/i })).toBeDisabled();
  });
});
