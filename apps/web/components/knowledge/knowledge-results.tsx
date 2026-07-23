"use client";

import { BookOpenIcon } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { EDUCATION_LEVEL_LABELS, SUBJECT_AREA_LABELS } from "@/types/curriculum";
import type { SearchResultItem } from "@/types/api";

export function KnowledgeResults({ results }: { results: SearchResultItem[] }) {
  return (
    <div className="grid gap-3 sm:grid-cols-2">
      {results.map((item) => (
        <Dialog key={item.cko_id}>
          <DialogTrigger asChild>
            <Card className="cursor-pointer py-4 transition-all hover:-translate-y-0.5 hover:border-primary/40 hover:shadow-glow-primary">
              <CardContent className="flex flex-col gap-2 px-4">
                <div className="flex items-start justify-between gap-2">
                  <h3 className="font-medium">{item.title}</h3>
                  <span className="flex size-7 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary">
                    <BookOpenIcon className="size-3.5" />
                  </span>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  <Badge variant="secondary">{SUBJECT_AREA_LABELS[item.subject_area]}</Badge>
                  <Badge variant="outline">{EDUCATION_LEVEL_LABELS[item.education_level]}</Badge>
                  <Badge variant="outline">{item.grade_or_year}</Badge>
                </div>
                <p className="text-xs text-muted-foreground">Topic: {item.topic_name}</p>
              </CardContent>
            </Card>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>{item.title}</DialogTitle>
              <DialogDescription>Knowledge object metadata</DialogDescription>
            </DialogHeader>
            <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
              <dt className="text-muted-foreground">CKO ID</dt>
              <dd className="truncate font-mono text-xs">{item.cko_id}</dd>
              <dt className="text-muted-foreground">Subject</dt>
              <dd>{SUBJECT_AREA_LABELS[item.subject_area]}</dd>
              <dt className="text-muted-foreground">Education level</dt>
              <dd>{EDUCATION_LEVEL_LABELS[item.education_level]}</dd>
              <dt className="text-muted-foreground">Class</dt>
              <dd>{item.grade_or_year}</dd>
              <dt className="text-muted-foreground">Topic</dt>
              <dd>
                {item.topic_name} ({item.topic_code})
              </dd>
              {item.score !== undefined ? (
                <>
                  <dt className="text-muted-foreground">Relevance score</dt>
                  <dd>{item.score.toFixed(3)}</dd>
                </>
              ) : null}
            </dl>
          </DialogContent>
        </Dialog>
      ))}
    </div>
  );
}
