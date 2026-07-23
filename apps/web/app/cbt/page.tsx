"use client";

import * as React from "react";

import { RequireAuth } from "@/components/auth/require-auth";
import { AppShell } from "@/components/layout/app-shell";
import { CBTSetupForm, type CBTSetupValues } from "@/components/cbt/cbt-setup-form";
import { QuestionPlayer } from "@/components/cbt/question-player";
import { ResultsView } from "@/components/cbt/results-view";
import { useApiErrorToast } from "@/hooks/use-api-error-toast";
import { useGenerateCBT, useSubmitCBT } from "@/hooks/use-cbt";
import { useCBTHistoryStore } from "@/store/cbt-history-store";
import type { CBTGenerateResponseData, CBTSubmitResponseData } from "@/types/api";

const SECONDS_PER_QUESTION = 90;

type Stage = "setup" | "in-progress" | "results";

export default function CBTPage() {
  return (
    <RequireAuth>
      <AppShell>
        <CBTContent />
      </AppShell>
    </RequireAuth>
  );
}

function CBTContent() {
  const [stage, setStage] = React.useState<Stage>("setup");
  const [test, setTest] = React.useState<CBTGenerateResponseData | null>(null);
  const [result, setResult] = React.useState<CBTSubmitResponseData | null>(null);
  const [currentIndex, setCurrentIndex] = React.useState(0);
  const [answers, setAnswers] = React.useState<Record<string, string>>({});

  const generate = useGenerateCBT();
  const submit = useSubmitCBT();
  const showErrorToast = useApiErrorToast();
  const recordResult = useCBTHistoryStore((state) => state.recordResult);

  const handleGenerate = (values: CBTSetupValues) => {
    generate.mutate(
      {
        subject_area: values.subjectArea,
        education_level: values.educationLevel,
        grade_or_year: values.gradeOrYear,
        num_questions: values.numQuestions,
        difficulty: values.difficulty === "any" ? null : values.difficulty,
        question_types: values.questionTypes.length > 0 ? values.questionTypes : null,
      },
      {
        onSuccess: (data) => {
          setTest(data);
          setAnswers({});
          setCurrentIndex(0);
          setStage("in-progress");
        },
        onError: (error) => showErrorToast(error, { title: "Couldn't generate a test" }),
      },
    );
  };

  const handleSubmit = () => {
    if (!test || submit.isPending) return;
    submit.mutate(
      {
        cbt_id: test.cbt_id,
        answers: Object.entries(answers)
          .filter(([, value]) => value.trim().length > 0)
          .map(([question_id, submitted_answer]) => ({ question_id, submitted_answer })),
      },
      {
        onSuccess: (data) => {
          setResult(data);
          recordResult({ cbtId: test.cbt_id, subjectArea: test.subject_area, completedAt: new Date().toISOString(), result: data });
          setStage("results");
        },
        onError: (error) => showErrorToast(error, { title: "Couldn't submit your answers" }),
      },
    );
  };

  const handleRetake = () => {
    setTest(null);
    setResult(null);
    setAnswers({});
    setCurrentIndex(0);
    setStage("setup");
  };

  return (
    <div className="mx-auto max-w-3xl px-4 py-6 sm:px-6">
      {stage === "setup" ? <CBTSetupForm onSubmit={handleGenerate} submitting={generate.isPending} /> : null}

      {stage === "in-progress" && test ? (
        <QuestionPlayer
          questions={test.questions}
          currentIndex={currentIndex}
          answers={answers}
          onAnswer={(questionId, value) => setAnswers((prev) => ({ ...prev, [questionId]: value }))}
          onNavigate={(index) => setCurrentIndex(Math.max(0, Math.min(test.questions.length - 1, index)))}
          onSubmit={handleSubmit}
          timerSeconds={test.questions.length * SECONDS_PER_QUESTION}
          onTimeExpire={handleSubmit}
        />
      ) : null}

      {stage === "results" && result ? <ResultsView result={result} onRetake={handleRetake} /> : null}
    </div>
  );
}
