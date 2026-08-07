"use client";

import * as React from "react";
import { ClockIcon, FlaskConicalIcon, InfoIcon, SearchIcon } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { useRetrievalPlayground } from "@/hooks/use-retrieval-playground";
import { ApiError } from "@/lib/api-client";
import type { RetrievedChunk } from "@/types/api";

/**
 * `display_title` is always formatted as "{subject} | {level} | {topic}"
 * server-side (CanonicalKnowledgeObject.display_title) — parsing it here
 * derives real Subject/Level/Topic display without inventing data, since
 * SearchResultItem (the real /search/semantic response shape) doesn't
 * return those as separate fields.
 */
function parseDisplayTitle(displayTitle: string): { subject: string; level: string; topic: string } | null {
  const parts = displayTitle.split("|").map((part) => part.trim());
  if (parts.length !== 3) return null;
  return { subject: parts[0]!, level: parts[1]!, topic: parts[2]! };
}

const UNAVAILABLE_FIELDS = [
  { label: "Request ID", reason: "Not returned by /search/semantic — only /chat's TutorMetadata includes it." },
  { label: "Conversation ID", reason: "Not returned by /search/semantic — only /chat's TutorMetadata includes it." },
  { label: "Provider", reason: "An LLM concept — /search/semantic is a pure retrieval call, no LLM involved." },
  { label: "Model", reason: "An LLM concept — /search/semantic is a pure retrieval call, no LLM involved." },
  { label: "Confidence", reason: "An LLM-answer concept — /search/semantic returns similarity scores, not answer confidence." },
];

export function RetrievalPlayground() {
  const [query, setQuery] = React.useState("");
  const [topK, setTopK] = React.useState(5);
  const playground = useRetrievalPlayground();

  const handleSubmit = (event: React.FormEvent) => {
    event.preventDefault();
    if (!query.trim()) return;
    playground.mutate({ query: query.trim(), top_k: topK });
  };

  const result = playground.data;
  const error = playground.error;
  const backendNotReady = error instanceof ApiError && error.status === 501;

  return (
    <div className="flex flex-col gap-6">
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Ask a question</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="flex flex-col gap-3 sm:flex-row">
            <div className="relative flex-1">
              <SearchIcon className="absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="e.g. How do plants make their own food using sunlight?"
                className="pl-9"
              />
            </div>
            <Input
              type="number"
              min={1}
              max={100}
              value={topK}
              onChange={(event) => setTopK(Number(event.target.value) || 5)}
              className="w-24"
              aria-label="Number of results"
            />
            <Button type="submit" loading={playground.isPending} disabled={!query.trim()}>
              <FlaskConicalIcon />
              Retrieve
            </Button>
          </form>
        </CardContent>
      </Card>

      {playground.isPending ? (
        <div className="flex flex-col gap-2">
          {[0, 1, 2].map((i) => (
            <Skeleton key={i} className="h-24 w-full" />
          ))}
        </div>
      ) : backendNotReady ? (
        <EmptyState
          icon={FlaskConicalIcon}
          title="Semantic search isn't reachable"
          description="POST /api/v1/search/semantic returned 501 — check the backend is running the milestone that implements it."
        />
      ) : playground.isError ? (
        <p className="py-8 text-center text-sm text-destructive">
          {error instanceof ApiError ? error.message : "Something went wrong while retrieving results."}
        </p>
      ) : result ? (
        <>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <MetaTile label="Retrieved Count" value={String(result.response.results.length)} />
            <MetaTile label="Response Time" value={`${result.responseTimeMs.toFixed(0)}ms`} icon={ClockIcon} />
            {UNAVAILABLE_FIELDS.map((field) => (
              <MetaTile key={field.label} label={field.label} value="—" reason={field.reason} />
            ))}
          </div>

          {result.response.results.length === 0 ? (
            <EmptyState
              icon={SearchIcon}
              title="No chunks retrieved"
              description="No CKOs are indexed yet, or none matched this query closely enough."
            />
          ) : (
            <ul className="flex flex-col gap-3">
              {result.response.results.map((chunk, index) => (
                <RetrievedChunkCard key={chunk.cko_id} chunk={chunk} rank={index + 1} />
              ))}
            </ul>
          )}
        </>
      ) : (
        <p className="py-12 text-center text-sm text-muted-foreground">Ask a question to inspect what the RAG pipeline retrieves.</p>
      )}
    </div>
  );
}

function RetrievedChunkCard({ chunk, rank }: { chunk: RetrievedChunk; rank: number }) {
  const parsed = parseDisplayTitle(chunk.display_title);

  return (
    <li>
      <Card>
        <CardContent className="flex flex-col gap-2 pt-6">
          <div className="flex items-start justify-between gap-3">
            <div className="flex items-center gap-2">
              <Badge variant="secondary">#{rank}</Badge>
              <span className="font-mono text-xs text-muted-foreground">{chunk.cko_id}</span>
            </div>
            <Badge variant={chunk.score >= 0.7 ? "success" : chunk.score >= 0.4 ? "warning" : "outline"}>
              score {chunk.score.toFixed(3)}
            </Badge>
          </div>
          <p className="text-sm font-medium">{chunk.display_title}</p>
          {parsed ? (
            <div className="flex flex-wrap gap-2 text-xs">
              <Badge variant="outline">Subject: {parsed.subject}</Badge>
              <Badge variant="outline">Level: {parsed.level}</Badge>
              <Badge variant="outline">Topic: {parsed.topic}</Badge>
            </div>
          ) : null}
        </CardContent>
      </Card>
    </li>
  );
}

function MetaTile({
  label,
  value,
  icon: Icon,
  reason,
}: {
  label: string;
  value: string;
  icon?: React.ComponentType<{ className?: string }>;
  reason?: string;
}) {
  const content = (
    <div className="rounded-xl border border-border p-3">
      <p className="flex items-center gap-1 text-xs text-muted-foreground">
        {Icon ? <Icon className="size-3" /> : null}
        {label}
        {reason ? <InfoIcon className="size-3" /> : null}
      </p>
      <p className="text-lg font-bold tabular-nums">{value}</p>
    </div>
  );

  if (!reason) return content;

  return (
    <Tooltip>
      <TooltipTrigger asChild>{content}</TooltipTrigger>
      <TooltipContent>{reason}</TooltipContent>
    </Tooltip>
  );
}
