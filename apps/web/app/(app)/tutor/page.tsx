"use client";

import * as React from "react";
import { useSearchParams } from "next/navigation";
import { SparklesIcon } from "lucide-react";

import { ChatInput } from "@/components/tutor/chat-input";
import { ChatMessage } from "@/components/tutor/chat-message";
import { ConversationToolbar } from "@/components/tutor/conversation-toolbar";
import { CurriculumSelector } from "@/components/tutor/curriculum-selector";
import { TypingIndicator } from "@/components/tutor/typing-indicator";
import { useApiErrorToast } from "@/hooks/use-api-error-toast";
import { useSendChatMessage } from "@/hooks/use-chat";
import { useConversationStore } from "@/store/conversation-store";
import { useCurriculumStore } from "@/store/curriculum-store";
import { useSessionStore } from "@/store/session-store";
import { useUserStore } from "@/store/user-store";
import type { ChatRequest } from "@/types/api";
import type { SubjectArea } from "@/types/curriculum";

export default function TutorPage() {
  return (
    <React.Suspense fallback={null}>
      <TutorContent />
    </React.Suspense>
  );
}

function TutorContent() {
  const searchParams = useSearchParams();
  const { turns, conversationId, addTurn, updateTurn, clear } = useConversationStore();
  const curriculum = useCurriculumStore();
  const { startSession, visitSubject } = useSessionStore();
  const studentId = useUserStore((state) => state.user?.id);
  const sendMessage = useSendChatMessage();
  const showErrorToast = useApiErrorToast();
  const scrollAnchorRef = React.useRef<HTMLDivElement>(null);

  // Pre-select the subject from a dashboard "Continue learning" / subject-grid link.
  React.useEffect(() => {
    const subjectParam = searchParams.get("subject") as SubjectArea | null;
    if (subjectParam) {
      curriculum.setSelection({ subjectArea: subjectParam });
    }
    // Only ever read on mount — the query param is a one-time hint, not a live binding.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  React.useEffect(() => {
    scrollAnchorRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [turns.length]);

  const buildRequest = (text: string): ChatRequest => ({
    text,
    student_id: studentId,
    conversation_id: conversationId,
    subject_area: curriculum.subjectArea,
    topic_code: curriculum.topicCode,
    grade_or_year: curriculum.gradeOrYear,
    education_level: curriculum.educationLevel,
    curriculum_version_id: curriculum.curriculumVersionId,
  });

  const ask = (text: string) => {
    const studentTurnId = crypto.randomUUID();
    addTurn({ id: studentTurnId, role: "student", text, createdAt: new Date().toISOString() });

    if (curriculum.subjectArea) {
      startSession(curriculum.subjectArea);
      visitSubject(curriculum.subjectArea);
    }

    const tutorTurnId = crypto.randomUUID();
    addTurn({ id: tutorTurnId, role: "tutor", text: "", createdAt: new Date().toISOString() });

    sendMessage.mutate(buildRequest(text), {
      onSuccess: (response) => {
        // PHASE 4 — Development-only pipeline diagnostics.
        // Never exposes data to end users — console only, stripped in
        // production builds by tree-shaking (process.env is inlined at
        // build time; the `if` branch is removed when NODE_ENV=production).
        if (process.env.NODE_ENV !== "production") {
          console.debug("[UEIE tutor]", {
            request_id: response.request_id,
            conversation_id: response.conversation_id,
            confidence: response.confidence,
            retrieved_count: response.metadata.retrieved_count,
            llm_provider: response.metadata.llm_provider,
            llm_model: response.metadata.llm_model,
            rubric_score: response.metadata.rubric_score,
            response_is_structured: response.metadata.response_is_structured,
          });
        }
        updateTurn(tutorTurnId, { response, isError: false });
      },
      onError: (error) => {
        showErrorToast(error, { title: "The tutor couldn't answer that" });
        updateTurn(tutorTurnId, {
          isError: true,
          text: "Something went wrong answering that question.",
        });
      },
    });
  };

  const retry = (tutorTurnId: string) => {
    const index = turns.findIndex((turn) => turn.id === tutorTurnId);
    const precedingStudentTurn = [...turns.slice(0, index)].reverse().find((turn) => turn.role === "student");
    if (!precedingStudentTurn) return;

    updateTurn(tutorTurnId, { isError: false, text: "" });
    sendMessage.mutate(buildRequest(precedingStudentTurn.text), {
      onSuccess: (response) => {
        if (process.env.NODE_ENV !== "production") {
          console.debug("[UEIE tutor retry]", {
            request_id: response.request_id,
            confidence: response.confidence,
            retrieved_count: response.metadata.retrieved_count,
          });
        }
        updateTurn(tutorTurnId, { response, isError: false });
      },
      onError: (error) => {
        showErrorToast(error, { title: "The tutor couldn't answer that" });
        updateTurn(tutorTurnId, { isError: true, text: "Something went wrong answering that question." });
      },
    });
  };

  return (
    <div className="flex h-[calc(100vh-3.5rem)] flex-col">
      <div className="flex flex-col gap-3 border-b border-border p-4">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-3">
            <span className="flex size-9 items-center justify-center rounded-xl bg-gradient-brand text-white shadow-glow-primary">
              <SparklesIcon className="size-4" />
            </span>
            <div>
              <h1 className="text-lg font-semibold">AI Tutor</h1>
              <p className="text-sm text-muted-foreground">Grounded in the Ugandan curriculum.</p>
            </div>
          </div>
          <ConversationToolbar turns={turns} onClear={clear} />
        </div>
        <CurriculumSelector />
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto p-4">
        {turns.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center gap-2 text-center text-muted-foreground">
            <p className="font-medium">Ask your first question</p>
            <p className="text-sm">Try: &quot;What is photosynthesis?&quot;</p>
          </div>
        ) : (
          turns.map((turn) =>
            turn.role === "tutor" && !turn.response && !turn.isError ? (
              <div key={turn.id} className="flex gap-3">
                <div className="size-8 shrink-0" />
                <TypingIndicator />
              </div>
            ) : (
              <ChatMessage key={turn.id} turn={turn} onRetry={retry} />
            ),
          )
        )}
        <div ref={scrollAnchorRef} />
      </div>

      <ChatInput onSend={ask} disabled={sendMessage.isPending} />
    </div>
  );
}
