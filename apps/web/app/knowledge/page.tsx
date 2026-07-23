"use client";

import * as React from "react";
import { ConstructionIcon, SearchIcon } from "lucide-react";

import { RequireAuth } from "@/components/auth/require-auth";
import { AppShell } from "@/components/layout/app-shell";
import { KnowledgeFilters, type KnowledgeFilterValues } from "@/components/knowledge/knowledge-filters";
import { KnowledgeResults } from "@/components/knowledge/knowledge-results";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useKnowledgeSearch } from "@/hooks/use-knowledge-search";
import { ApiError } from "@/lib/api-client";

const EMPTY_FILTERS: KnowledgeFilterValues = {
  subjectArea: null,
  educationLevel: null,
  gradeOrYear: null,
  topicCode: null,
  curriculumVersionId: null,
};

export default function KnowledgePage() {
  return (
    <RequireAuth>
      <AppShell>
        <KnowledgeContent />
      </AppShell>
    </RequireAuth>
  );
}

function KnowledgeContent() {
  const [query, setQuery] = React.useState("");
  const [filters, setFilters] = React.useState<KnowledgeFilterValues>(EMPTY_FILTERS);

  const { data, error, isFetching, isError } = useKnowledgeSearch({
    query,
    subject_area: filters.subjectArea,
    education_level: filters.educationLevel,
    grade_or_year: filters.gradeOrYear,
    topic_code: filters.topicCode,
    curriculum_version_id: filters.curriculumVersionId,
  });

  const backendNotReady = error instanceof ApiError && error.status === 501;

  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-6 px-4 py-6 sm:px-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Knowledge base</h1>
        <p className="text-muted-foreground">Search the curriculum repository by keyword and filters.</p>
      </div>

      <div className="relative">
        <SearchIcon className="absolute top-1/2 left-4 size-4 -translate-y-1/2 text-muted-foreground" />
        <Input
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Search topics, e.g. fractions, photosynthesis…"
          className="h-12 rounded-xl pl-11 text-base shadow-soft"
        />
      </div>

      <KnowledgeFilters value={filters} onChange={(patch) => setFilters((prev) => ({ ...prev, ...patch }))} />

      {query.trim().length === 0 ? (
        <p className="py-12 text-center text-sm text-muted-foreground">Start typing to search the knowledge base.</p>
      ) : isFetching ? (
        <div className="grid gap-3 sm:grid-cols-2">
          {[0, 1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-28 w-full" />
          ))}
        </div>
      ) : backendNotReady ? (
        <div className="flex flex-col items-center gap-2 rounded-lg border border-dashed border-border py-12 text-center text-muted-foreground">
          <ConstructionIcon className="size-8" />
          <p className="font-medium text-foreground">Search isn&apos;t live yet</p>
          <p className="max-w-sm text-sm">
            The knowledge search API is defined but not yet implemented on the backend — this page is fully wired and
            will work the moment it is. See the root README&apos;s &quot;Remaining MVP tasks&quot;.
          </p>
        </div>
      ) : isError ? (
        <p className="py-12 text-center text-sm text-destructive">
          {error instanceof ApiError ? error.message : "Something went wrong while searching."}
        </p>
      ) : data && data.results.length > 0 ? (
        <KnowledgeResults results={data.results} />
      ) : (
        <p className="py-12 text-center text-sm text-muted-foreground">No results found.</p>
      )}
    </div>
  );
}
