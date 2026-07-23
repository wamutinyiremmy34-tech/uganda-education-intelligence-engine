"use client";

import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import {
  EDUCATION_LEVELS,
  EDUCATION_LEVEL_LABELS,
  GRADE_OPTIONS_BY_LEVEL,
  SUBJECT_AREAS,
  SUBJECT_AREA_LABELS,
  type EducationLevel,
  type SubjectArea,
} from "@/types/curriculum";

export interface KnowledgeFilterValues {
  subjectArea: SubjectArea | null;
  educationLevel: EducationLevel | null;
  gradeOrYear: string | null;
  topicCode: string | null;
  curriculumVersionId: string | null;
}

export function KnowledgeFilters({
  value,
  onChange,
}: {
  value: KnowledgeFilterValues;
  onChange: (patch: Partial<KnowledgeFilterValues>) => void;
}) {
  const gradeOptions = value.educationLevel ? GRADE_OPTIONS_BY_LEVEL[value.educationLevel] : [];

  return (
    <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
      <Select value={value.subjectArea ?? "any"} onValueChange={(v) => onChange({ subjectArea: v === "any" ? null : (v as SubjectArea) })}>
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
        value={value.educationLevel ?? "any"}
        onValueChange={(v) => onChange({ educationLevel: v === "any" ? null : (v as EducationLevel), gradeOrYear: null })}
      >
        <SelectTrigger>
          <SelectValue placeholder="Level" />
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

      <Select value={value.gradeOrYear ?? "any"} onValueChange={(v) => onChange({ gradeOrYear: v === "any" ? null : v })} disabled={!value.educationLevel}>
        <SelectTrigger>
          <SelectValue placeholder="Class" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="any">Any class</SelectItem>
          {gradeOptions.map((grade) => (
            <SelectItem key={grade} value={grade}>
              {grade}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      <Select value={value.topicCode ?? "any"} onValueChange={(v) => onChange({ topicCode: v === "any" ? null : v })}>
        <SelectTrigger>
          <SelectValue placeholder="Topic" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="any">Any topic</SelectItem>
        </SelectContent>
      </Select>
    </div>
  );
}
