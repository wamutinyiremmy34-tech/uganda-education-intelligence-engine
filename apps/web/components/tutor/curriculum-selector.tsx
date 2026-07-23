"use client";

import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useCurriculumStore } from "@/store/curriculum-store";
import {
  EDUCATION_LEVELS,
  EDUCATION_LEVEL_LABELS,
  GRADE_OPTIONS_BY_LEVEL,
  SUBJECT_AREAS,
  SUBJECT_AREA_LABELS,
  type EducationLevel,
  type SubjectArea,
} from "@/types/curriculum";

/** Education Level / Class / Subject selector — shared by the Tutor and CBT pages via `curriculum-store`. */
export function CurriculumSelector() {
  const { educationLevel, gradeOrYear, subjectArea, setSelection } = useCurriculumStore();

  const gradeOptions = educationLevel ? GRADE_OPTIONS_BY_LEVEL[educationLevel] : [];

  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
      <Select
        value={educationLevel ?? undefined}
        onValueChange={(value: EducationLevel) => setSelection({ educationLevel: value, gradeOrYear: null })}
      >
        <SelectTrigger className="w-full">
          <SelectValue placeholder="Education level" />
        </SelectTrigger>
        <SelectContent>
          {EDUCATION_LEVELS.map((level) => (
            <SelectItem key={level} value={level}>
              {EDUCATION_LEVEL_LABELS[level]}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      <Select
        value={gradeOrYear ?? undefined}
        onValueChange={(value) => setSelection({ gradeOrYear: value })}
        disabled={!educationLevel}
      >
        <SelectTrigger className="w-full">
          <SelectValue placeholder={educationLevel ? "Class" : "Select level first"} />
        </SelectTrigger>
        <SelectContent>
          {gradeOptions.map((grade) => (
            <SelectItem key={grade} value={grade}>
              {grade}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      <Select value={subjectArea ?? undefined} onValueChange={(value: SubjectArea) => setSelection({ subjectArea: value })}>
        <SelectTrigger className="w-full">
          <SelectValue placeholder="Subject" />
        </SelectTrigger>
        <SelectContent>
          {SUBJECT_AREAS.map((subject) => (
            <SelectItem key={subject} value={subject}>
              {SUBJECT_AREA_LABELS[subject]}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}
