import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { ChatMessage } from "./chat-message";
import type { ConversationTurn } from "@/types/api";

describe("ChatMessage", () => {
  it("renders a student turn as plain text", () => {
    const turn: ConversationTurn = { id: "1", role: "student", text: "What is photosynthesis?", createdAt: "" };
    render(<ChatMessage turn={turn} />);

    expect(screen.getByText("What is photosynthesis?")).toBeInTheDocument();
  });

  it("renders a tutor turn's structured response fields", () => {
    const turn: ConversationTurn = {
      id: "2",
      role: "tutor",
      text: "",
      createdAt: "",
      response: {
        answer: "Photosynthesis is how plants make food.",
        key_points: ["Uses sunlight"],
        examples: ["A green leaf"],
        practice_questions: ["What gas is released?"],
        learning_outcomes: ["Explain photosynthesis"],
        confidence: 0.8,
        metadata: {},
      },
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
    const turn: ConversationTurn = { id: "3", role: "tutor", text: "Something went wrong.", createdAt: "", isError: true };
    render(<ChatMessage turn={turn} onRetry={onRetry} />);

    expect(screen.getByText("Something went wrong.")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /retry/i }));

    expect(onRetry).toHaveBeenCalledWith("3");
  });
});
