"use client";

import * as React from "react";
import { SearchIcon } from "lucide-react";

import { KnowledgeLibraryTable } from "@/components/knowledge-admin/knowledge-library-table";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { useKnowledgeLibrary } from "@/hooks/use-knowledge-library";
import { ApiError } from "@/lib/api-client";
import {
  CKO_STATUSES,
  CKO_STATUS_LABELS,
  EDUCATION_LEVELS,
  EDUCATION_LEVEL_LABELS,
  GRADE_OPTIONS_BY_LEVEL,
  SUBJECT_AREAS,
  SUBJECT_AREA_LABELS,
  type CKOStatus,
  type EducationLevel,
  type SubjectArea,
} from "@/types/curriculum";

const PAGE_SIZE = 20;

export default function KnowledgeLibraryPage() {
  const [page, setPage] = React.useState(1);
  const [keyword, setKeyword] = React.useState("");
  const [subjectArea, setSubjectArea] = React.useState<SubjectArea | null>(null);
  const [educationLevel, setEducationLevel] = React.useState<EducationLevel | null>(null);
  const [gradeOrYear, setGradeOrYear] = React.useState<string | null>(null);
  const [knowledgeType, setKnowledgeType] = React.useState<CKOStatus | null>(null);

  const gradeOptions = educationLevel ? GRADE_OPTIONS_BY_LEVEL[educationLevel] : [];

  const { data, error, isLoading, isError } = useKnowledgeLibrary({
    page,
    pageSize: PAGE_SIZE,
    search: keyword.trim() || null,
    subjectArea,
    educationLevel,
    gradeOrYear,
    knowledgeType,
  });

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-6 sm:px-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Knowledge Library</h1>
        <p className="text-muted-foreground">Browse, search, and filter every Canonical Knowledge Object.</p>
      </div>

      <div className="flex flex-col gap-3">
        <div className="relative">
          <SearchIcon className="absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            value={keyword}
            onChange={(event) => {
              setKeyword(event.target.value);
              setPage(1);
            }}
            placeholder="Search by keyword…"
            className="pl-9"
          />
        </div>
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6">
          <Select
            value={subjectArea ?? "any"}
            onValueChange={(v) => {
              setSubjectArea(v === "any" ? null : (v as SubjectArea));
              setPage(1);
            }}
          >
            <SelectTrigger>
              <SelectValue placeholder="Subject" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="any">Any subject</SelectItem>
              {SUBJECT_AREAS.map((subject) => (
                <SelectItem key={subject} value={subject}>
                  {SUBJECT_AREA_LABELS[subject]}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          <Select
            value={educationLevel ?? "any"}
            onValueChange={(v) => {
              setEducationLevel(v === "any" ? null : (v as EducationLevel));
              setGradeOrYear(null);
              setPage(1);
            }}
          >
            <SelectTrigger>
              <SelectValue placeholder="Education Level" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="any">Any level</SelectItem>
              {EDUCATION_LEVELS.map((level) => (
                <SelectItem key={level} value={level}>
                  {EDUCATION_LEVEL_LABELS[level]}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          <Select
            value={gradeOrYear ?? "any"}
            onValueChange={(v) => {
              setGradeOrYear(v === "any" ? null : v);
              setPage(1);
            }}
            disabled={!educationLevel}
          >
            <SelectTrigger>
              <SelectValue placeholder="Grade" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="any">Any grade</SelectItem>
              {gradeOptions.map((grade) => (
                <SelectItem key={grade} value={grade}>
                  {grade}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          <DisabledFilter label="Topic" reason="No topic-code picker is wired here — Search above already matches topic name." />

          <Select
            value={knowledgeType ?? "any"}
            onValueChange={(v) => {
              setKnowledgeType(v === "any" ? null : (v as CKOStatus));
              setPage(1);
            }}
          >
            <SelectTrigger>
              <SelectValue placeholder="Knowledge Type" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="any">Any type</SelectItem>
              {CKO_STATUSES.map((status) => (
                <SelectItem key={status} value={status}>
                  {CKO_STATUS_LABELS[status]}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>

      {isLoading ? (
        <div className="flex flex-col gap-2">
          {[0, 1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-10 w-full" />
          ))}
        </div>
      ) : isError ? (
        <p className="py-12 text-center text-sm text-destructive">
          {error instanceof ApiError ? error.message : "Something went wrong while loading the knowledge library."}
        </p>
      ) : data && data.data.length > 0 ? (
        <KnowledgeLibraryTable data={data.data} pagination={data.pagination} page={page} onPageChange={setPage} />
      ) : (
        <p className="py-12 text-center text-sm text-muted-foreground">No knowledge objects found.</p>
      )}
    </div>
  );
}

function DisabledFilter({ label, reason }: { label: string; reason: string }) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <div>
          <Select disabled>
            <SelectTrigger>
              <SelectValue placeholder={label} />
            </SelectTrigger>
          </Select>
        </div>
      </TooltipTrigger>
      <TooltipContent>{reason}</TooltipContent>
    </Tooltip>
  );
}
