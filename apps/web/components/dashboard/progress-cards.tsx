"use client";

import { CheckCircle2Icon, MessageCircleIcon, TrendingUpIcon } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { CircularProgress } from "@/components/ui/circular-progress";
import { useCBTHistoryStore } from "@/store/cbt-history-store";
import { useConversationStore } from "@/store/conversation-store";

/**
 * Real, locally-derived counts from this browser's own activity — not
 * fabricated percentages. No backend "student progress" endpoint is
 * wired to the frontend yet (see the root README's "Remaining MVP
 * tasks"); when one exists, this component should read from it instead.
 */
export function ProgressCards() {
  const questionsAsked = useConversationStore((state) => state.turns.filter((t) => t.role === "student").length);
  const history = useCBTHistoryStore((state) => state.history);

  const testsTaken = history.length;
  const averageScore =
    testsTaken > 0 ? Math.round(history.reduce((sum, entry) => sum + entry.result.score_percentage, 0) / testsTaken) : null;

  const cards = [
    { icon: MessageCircleIcon, label: "Questions asked", value: String(questionsAsked) },
    { icon: CheckCircle2Icon, label: "Tests taken", value: String(testsTaken) },
  ];

  return (
    <div className="grid gap-4 sm:grid-cols-3">
      {cards.map((card) => (
        <Card key={card.label}>
          <CardHeader className="flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">{card.label}</CardTitle>
            <span className="flex size-8 items-center justify-center rounded-lg bg-primary/10 text-primary">
              <card.icon className="size-4" />
            </span>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold tabular-nums">{card.value}</p>
          </CardContent>
        </Card>
      ))}

      <Card>
        <CardHeader className="flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium text-muted-foreground">Average score</CardTitle>
          <span className="flex size-8 items-center justify-center rounded-lg bg-primary/10 text-primary">
            <TrendingUpIcon className="size-4" />
          </span>
        </CardHeader>
        <CardContent className="flex items-center gap-3">
          {averageScore === null ? (
            <p className="text-2xl font-bold">—</p>
          ) : (
            <CircularProgress value={averageScore} size={44} strokeWidth={4}>
              <span className="text-xs font-bold tabular-nums">{averageScore}%</span>
            </CircularProgress>
          )}
          <p className="text-xs text-muted-foreground">
            {testsTaken > 0 ? `Across ${testsTaken} test${testsTaken === 1 ? "" : "s"}` : "Take a test to see this"}
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
