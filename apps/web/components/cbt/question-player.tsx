"use client";

import { ChevronLeftIcon, ChevronRightIcon } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { CBTTimer } from "@/components/cbt/cbt-timer";
import { Input } from "@/components/ui/input";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { cn } from "@/lib/utils";
import { ASSESSMENT_ITEM_TYPE_LABELS, DIFFICULTY_LEVEL_LABELS } from "@/types/curriculum";
import type { CBTQuestionData } from "@/types/api";

const CHOICE_TYPES = new Set(["multiple_choice", "true_false"]);

export function QuestionPlayer({
  questions,
  currentIndex,
  answers,
  onAnswer,
  onNavigate,
  onSubmit,
  timerSeconds,
  onTimeExpire,
}: {
  questions: CBTQuestionData[];
  currentIndex: number;
  answers: Record<string, string>;
  onAnswer: (questionId: string, value: string) => void;
  onNavigate: (index: number) => void;
  onSubmit: () => void;
  timerSeconds: number;
  onTimeExpire: () => void;
}) {
  const question = questions[currentIndex];
  const answeredCount = Object.values(answers).filter((value) => value.trim().length > 0).length;

  if (!question) return null;

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between gap-2">
        <div>
          <p className="text-sm text-muted-foreground">
            Question {currentIndex + 1} of {questions.length} · {answeredCount} answered
          </p>
        </div>
        <CBTTimer totalSeconds={timerSeconds} onExpire={onTimeExpire} />
      </div>

      <div className="flex flex-wrap gap-1.5">
        {questions.map((q, index) => (
          <button
            key={q.question_id}
            type="button"
            onClick={() => onNavigate(index)}
            className={cn(
              "flex size-8 items-center justify-center rounded-lg border text-xs font-semibold transition-all",
              index === currentIndex && "border-primary ring-2 ring-primary/30",
              answers[q.question_id]?.trim() ? "border-success/40 bg-success/10 text-success" : "border-border bg-muted",
            )}
            aria-label={`Go to question ${index + 1}`}
            aria-current={index === currentIndex}
          >
            {index + 1}
          </button>
        ))}
      </div>

      <Card>
        <CardHeader className="flex-row flex-wrap items-center gap-2 space-y-0">
          <Badge variant="outline">{ASSESSMENT_ITEM_TYPE_LABELS[question.item_type]}</Badge>
          <Badge variant="outline">{DIFFICULTY_LEVEL_LABELS[question.difficulty]}</Badge>
          <Badge variant="secondary">
            {question.marks} mark{question.marks === 1 ? "" : "s"}
          </Badge>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          <p className="text-base font-medium">{question.question}</p>

          {CHOICE_TYPES.has(question.item_type) && question.options.length > 0 ? (
            <RadioGroup
              value={answers[question.question_id] ?? ""}
              onValueChange={(value) => onAnswer(question.question_id, value)}
            >
              {question.options.map((option) => (
                <label
                  key={option}
                  className="flex cursor-pointer items-center gap-3 rounded-xl border border-input p-3 text-sm transition-colors has-[[data-state=checked]]:border-primary has-[[data-state=checked]]:bg-primary/5"
                >
                  <RadioGroupItem value={option} />
                  {option}
                </label>
              ))}
            </RadioGroup>
          ) : (
            <Input
              value={answers[question.question_id] ?? ""}
              onChange={(event) => onAnswer(question.question_id, event.target.value)}
              placeholder="Type your answer…"
            />
          )}
        </CardContent>
      </Card>

      <div className="flex items-center justify-between">
        <Button variant="outline" onClick={() => onNavigate(currentIndex - 1)} disabled={currentIndex === 0}>
          <ChevronLeftIcon />
          Previous
        </Button>
        {currentIndex === questions.length - 1 ? (
          <Button onClick={onSubmit}>Submit test</Button>
        ) : (
          <Button onClick={() => onNavigate(currentIndex + 1)}>
            Next
            <ChevronRightIcon />
          </Button>
        )}
      </div>
      {currentIndex !== questions.length - 1 ? (
        <Button variant="ghost" size="sm" onClick={onSubmit} className="self-end text-muted-foreground">
          Submit early
        </Button>
      ) : null}
    </div>
  );
}
