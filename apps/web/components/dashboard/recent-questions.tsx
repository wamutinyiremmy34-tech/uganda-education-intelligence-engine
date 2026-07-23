"use client";

import Link from "next/link";
import { MessageCircleIcon } from "lucide-react";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useConversationStore } from "@/store/conversation-store";

export function RecentQuestions() {
  const turns = useConversationStore((state) => state.turns);
  const recentQuestions = turns
    .filter((turn) => turn.role === "student")
    .slice(-5)
    .reverse();

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <span className="flex size-7 items-center justify-center rounded-lg bg-primary/10 text-primary">
            <MessageCircleIcon className="size-3.5" />
          </span>
          Recent questions
        </CardTitle>
        <CardDescription>Your last questions to the AI tutor.</CardDescription>
      </CardHeader>
      <CardContent>
        {recentQuestions.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            No questions yet.{" "}
            <Link href="/tutor" className="font-medium text-foreground hover:underline">
              Ask one now
            </Link>
            .
          </p>
        ) : (
          <ul className="flex flex-col gap-3">
            {recentQuestions.map((turn) => (
              <li key={turn.id} className="text-sm">
                <Link href="/tutor" className="line-clamp-2 hover:underline">
                  {turn.text}
                </Link>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
