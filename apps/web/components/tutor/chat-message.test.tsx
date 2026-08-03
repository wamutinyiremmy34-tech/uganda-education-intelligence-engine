import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { ChatMessage } from "./chat-message";
import type { ChatResponseData, ConversationTurn, TutorMetadata } from "@/types/api";

// ── Shared fixture helpers ──────────────────────────────────────────────────

/** Minimal TutorMetadata that satisfies the full typed interface. */
const STUB_METADATA: TutorMetadata = {
  request_id: "test-req-id-001",
  intent: "tutor",
  skill_name: "tutor_skill",
  prompt_template_id: "tutor.v1",
  retrieved_count: 0,
  source_cko_ids: [],
  llm_provider: "fake",
  llm_model: "stub-model",
  llm_finish_reason: "stop",
  prompt_tokens_estimated: 10,
  prompt_tokens_actual: null,
  completion_tokens_actual: null,
  prompt_preview: "You are a patient tutor…",
  rubric_code: "tutor-response-v1",
  rubric_score: 80,
  response_is_structured: true,
  session_id: null,
};

/** Build a ChatResponseData with sane defaults, overrideable per test. */
function makeResponse(overrides: Partial<ChatResponseData> = {}): ChatResponseData {
  return {
    answer: "Photosynthesis is how plants make food.",
    key_points: ["Uses sunlight"],
    examples: ["A green leaf"],
    practice_questions: ["What gas is released?"],
    learning_outcomes: ["Explain photosynthesis"],
    confidence: 0.8,
    request_id: "test-req-id-001",
    conversation_id: null,
    sources: [],
    metadata: STUB_METADATA,
    ...overrides,
  };
}

// ── Tests ───────────────────────────────────────────────────────────────────

describe("ChatMessage", () => {
  it("renders a student turn as plain text", () => {
    const turn: ConversationTurn = {
      id: "1",
      role: "student",
      text: "What is photosynthesis?",
      createdAt: "",
    };
    render(<ChatMessage turn={turn} />);

    expect(screen.getByText("What is photosynthesis?")).toBeInTheDocument();
  });

  it("renders a tutor turn's structured response fields", () => {
    const turn: ConversationTurn = {
      id: "2",
      role: "tutor",
      text: "",
      createdAt: "",
      response: makeResponse(),
    };
    render(<ChatMessage turn={turn} />);

    expect(screen.getByText("Photosynthesis is how plants make food.")).toBeInTheDocument();
    expect(screen.getByText("Uses sunlight")).toBeInTheDocument();
    expect(screen.getByText("A green leaf")).toBeInTheDocument();
    expect(screen.getByText("What gas is released?")).toBeInTheDocument();
    expect(screen.getByText("Explain photosynthesis")).toBeInTheDocument();
    expect(screen.getByText("High confidence")).toBeInTheDocument();
  });

  it("renders an error turn with a retry button that calls onRetry", async () => {
    const onRetry = vi.fn();
    const turn: ConversationTurn = {
      id: "3",
      role: "tutor",
      text: "Something went wrong.",
      createdAt: "",
      isError: true,
    };
    render(<ChatMessage turn={turn} onRetry={onRetry} />);

    expect(screen.getByText("Something went wrong.")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /retry/i }));

    expect(onRetry).toHaveBeenCalledWith("3");
  });

  it("shows curriculum sources when sources are present", () => {
    const turn: ConversationTurn = {
      id: "4",
      role: "tutor",
      text: "",
      createdAt: "",
      response: makeResponse({
        confidence: 0.9,
        sources: [
          {
            cko_id: "cko-bio-001",
            subject: "biology",
            topic: "Photosynthesis",
            grade: "S2",
            score: 0.91,
            text_preview: "Photosynthesis is the process by which green plants…",
          },
        ],
        metadata: {
          ...STUB_METADATA,
          retrieved_count: 1,
          source_cko_ids: ["cko-bio-001"],
        },
      }),
    };
    render(<ChatMessage turn={turn} />);

    // Sources panel header
    expect(screen.getByText(/curriculum sources/i)).toBeInTheDocument();
    // Topic name
    expect(screen.getByText("Photosynthesis")).toBeInTheDocument();
    // Metadata line
    expect(screen.getByText(/biology/i)).toBeInTheDocument();
    // Text preview
    expect(screen.getByText(/photosynthesis is the process/i)).toBeInTheDocument();
  });

  it("does not render a sources panel when sources is empty", () => {
    const turn: ConversationTurn = {
      id: "5",
      role: "tutor",
      text: "",
      createdAt: "",
      response: makeResponse({ sources: [] }),
    };
    render(<ChatMessage turn={turn} />);

    expect(screen.queryByText(/curriculum sources/i)).not.toBeInTheDocument();
  });

  it("shows medium-confidence badge when confidence is 0.5", () => {
    const turn: ConversationTurn = {
      id: "6",
      role: "tutor",
      text: "",
      createdAt: "",
      response: makeResponse({ confidence: 0.5 }),
    };
    render(<ChatMessage turn={turn} />);

    expect(screen.getByText("Medium confidence")).toBeInTheDocument();
  });

  it("shows low-confidence badge when confidence is 0.2", () => {
    const turn: ConversationTurn = {
      id: "7",
      role: "tutor",
      text: "",
      createdAt: "",
      response: makeResponse({ confidence: 0.2 }),
    };
    render(<ChatMessage turn={turn} />);

    expect(screen.getByText("Low confidence")).toBeInTheDocument();
  });
});
