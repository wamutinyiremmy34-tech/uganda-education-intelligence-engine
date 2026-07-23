"use client";

import Link from "next/link";
import { ArrowRightIcon, ClockIcon } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useSessionStore } from "@/store/session-store";
import { SUBJECT_AREA_LABELS } from "@/types/curriculum";

function timeAgo(iso: string): string {
  const diffMs = Date.now() - new Date(iso).getTime();
  const minutes = Math.round(diffMs / 60_000);
  if (minutes < 1) return "just now";
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  return `${Math.round(hours / 24)}d ago`;
}

export function LearningSessionCard() {
  const { sessionStartedAt, activeSubject, recentSubjects } = useSessionStore();

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <span className="flex size-7 items-center justify-center rounded-lg bg-primary/10 text-primary">
            <ClockIcon className="size-3.5" />
          </span>
          Learning session
        </CardTitle>
        <CardDescription>
          {sessionStartedAt
            ? `Active since ${timeAgo(sessionStartedAt)}${activeSubject ? ` — ${SUBJECT_AREA_LABELS[activeSubject]}` : ""}`
            : "No active session yet — ask a question to start one."}
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        {recentSubjects.length > 0 ? (
          <div>
            <p className="mb-2 text-sm font-medium">Continue learning</p>
            <div className="flex flex-wrap gap-2">
              {recentSubjects.map((entry) => (
                <Button key={entry.subjectArea} variant="outline" size="sm" asChild>
                  <Link href={`/tutor?subject=${entry.subjectArea}`}>
                    <Badge variant="secondary" className="mr-1">
                      {SUBJECT_AREA_LABELS[entry.subjectArea]}
                    </Badge>
                    <ArrowRightIcon className="size-3.5" />
                  </Link>
                </Button>
              ))}
            </div>
          </div>
        ) : (
          <Button asChild>
            <Link href="/tutor">
              Ask your first question
              <ArrowRightIcon />
            </Link>
          </Button>
        )}
      </CardContent>
    </Card>
  );
}
