"use client";

import { CheckCircle2Icon, RotateCcwIcon, XCircleIcon } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { CircularProgress } from "@/components/ui/circular-progress";
import { cn } from "@/lib/utils";
import type { CBTSubmitResponseData } from "@/types/api";

function scoreBand(percentage: number): { label: string; variant: "success" | "warning" | "destructive" } {
  if (percentage >= 70) return { label: "Great work", variant: "success" };
  if (percentage >= 40) return { label: "Keep practicing", variant: "warning" };
  return { label: "Needs review", variant: "destructive" };
}

export function ResultsView({ result, onRetake }: { result: CBTSubmitResponseData; onRetake: () => void }) {
  const band = scoreBand(result.score_percentage);

  return (
    <div className="flex flex-col gap-6">
      <Card>
        <CardHeader className="items-center text-center">
          <Badge variant={band.variant} className="mb-2">
            {band.label}
          </Badge>
          <CircularProgress value={result.score_percentage} size={128} strokeWidth={10} className="my-2">
            <div className="flex flex-col items-center">
              <span className="text-3xl font-bold tabular-nums">{Math.round(result.score_percentage)}%</span>
            </div>
          </CircularProgress>
          <p className="text-sm text-muted-foreground">
            {result.total_marks_awarded} / {result.total_marks_possible} marks
          </p>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          <Button onClick={onRetake} variant="outline" className="w-fit self-center">
            <RotateCcwIcon />
            Take another test
          </Button>
        </CardContent>
      </Card>

      <div className="flex flex-col gap-4">
        <h2 className="text-sm font-semibold text-muted-foreground">Question breakdown</h2>
        {result.results.map((item, index) => (
          <Card key={item.question_id} className={cn(item.is_correct ? "border-success/30" : "border-destructive/30")}>
            <CardContent className="flex flex-col gap-2 pt-6">
              <div className="flex items-start gap-2">
                {item.is_correct ? (
                  <CheckCircle2Icon className="mt-0.5 size-4 shrink-0 text-success" />
                ) : (
                  <XCircleIcon className="mt-0.5 size-4 shrink-0 text-destructive" />
                )}
                <p className="text-sm font-medium">
                  {index + 1}. {item.question}
                </p>
              </div>
              <div className="grid gap-1 pl-6 text-sm">
                <p>
                  <span className="text-muted-foreground">Your answer: </span>
                  {item.submitted_answer || <span className="italic text-muted-foreground">No answer</span>}
                </p>
                {!item.is_correct ? (
                  <p>
                    <span className="text-muted-foreground">Correct answer: </span>
                    {item.correct_answer}
                  </p>
                ) : null}
                <p className="text-muted-foreground">{item.explanation}</p>
                <p className="text-xs text-muted-foreground">
                  {item.marks_awarded} / {item.marks_possible} marks
                </p>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
