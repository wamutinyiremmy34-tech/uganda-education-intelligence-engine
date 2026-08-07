import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { RetrievalPlayground } from "./retrieval-playground";

const mutateMock = vi.fn();
const useRetrievalPlaygroundMock = vi.fn();

vi.mock("@/hooks/use-retrieval-playground", () => ({
  useRetrievalPlayground: () => useRetrievalPlaygroundMock(),
}));

describe("RetrievalPlayground", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("submits the query and top_k to the mutation on Retrieve", async () => {
    useRetrievalPlaygroundMock.mockReturnValue({ mutate: mutateMock, isPending: false, isError: false, data: undefined, error: null });
    render(<RetrievalPlayground />);

    await userEvent.type(screen.getByPlaceholderText(/how do plants make/i), "photosynthesis");
    await userEvent.click(screen.getByRole("button", { name: /retrieve/i }));

    expect(mutateMock).toHaveBeenCalledWith({ query: "photosynthesis", top_k: 5 });
  });

  it("renders retrieved chunks with rank, score, and parsed subject/level/topic", () => {
    useRetrievalPlaygroundMock.mockReturnValue({
      mutate: mutateMock,
      isPending: false,
      isError: false,
      error: null,
      data: {
        response: {
          query: "photosynthesis",
          results: [{ cko_id: "cko-sci-p5-001", display_title: "Science | P5 | Photosynthesis", score: 0.87 }],
        },
        responseTimeMs: 123,
      },
    });

    render(<RetrievalPlayground />);

    expect(screen.getByText("#1")).toBeInTheDocument();
    expect(screen.getByText("score 0.870")).toBeInTheDocument();
    expect(screen.getByText("Subject: Science")).toBeInTheDocument();
    expect(screen.getByText("Topic: Photosynthesis")).toBeInTheDocument();
    expect(screen.getByText("123ms")).toBeInTheDocument();
  });

  it("honestly marks Provider/Model/Confidence/Request ID/Conversation ID as unavailable rather than showing fake values", () => {
    useRetrievalPlaygroundMock.mockReturnValue({
      mutate: mutateMock,
      isPending: false,
      isError: false,
      error: null,
      data: { response: { query: "x", results: [] }, responseTimeMs: 10 },
    });

    render(<RetrievalPlayground />);

    expect(screen.getByText("Provider")).toBeInTheDocument();
    expect(screen.getByText("Confidence")).toBeInTheDocument();
    // Each unavailable tile renders "—" as its value.
    expect(screen.getAllByText("—").length).toBeGreaterThanOrEqual(5);
  });
});
