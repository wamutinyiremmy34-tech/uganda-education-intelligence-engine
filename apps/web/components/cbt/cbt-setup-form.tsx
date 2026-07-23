"use client";

import { Controller, useForm } from "react-hook-form";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useCurriculumStore } from "@/store/curriculum-store";
import {
  ASSESSMENT_ITEM_TYPES,
  ASSESSMENT_ITEM_TYPE_LABELS,
  DIFFICULTY_LEVELS,
  DIFFICULTY_LEVEL_LABELS,
  EDUCATION_LEVELS,
  EDUCATION_LEVEL_LABELS,
  GRADE_OPTIONS_BY_LEVEL,
  SUBJECT_AREAS,
  SUBJECT_AREA_LABELS,
  type AssessmentItemType,
  type DifficultyLevel,
  type EducationLevel,
  type SubjectArea,
} from "@/types/curriculum";

export interface CBTSetupValues {
  subjectArea: SubjectArea;
  educationLevel: EducationLevel | null;
  gradeOrYear: string | null;
  numQuestions: number;
  difficulty: DifficultyLevel | "any";
  questionTypes: AssessmentItemType[];
}

export function CBTSetupForm({ onSubmit, submitting }: { onSubmit: (values: CBTSetupValues) => void; submitting: boolean }) {
  const curriculum = useCurriculumStore();

  const form = useForm<CBTSetupValues>({
    defaultValues: {
      subjectArea: curriculum.subjectArea ?? "mathematics",
      educationLevel: curriculum.educationLevel,
      gradeOrYear: curriculum.gradeOrYear,
      numQuestions: 10,
      difficulty: "any",
      questionTypes: [],
    },
  });

  const educationLevel = form.watch("educationLevel");
  const gradeOptions = educationLevel ? GRADE_OPTIONS_BY_LEVEL[educationLevel] : [];

  return (
    <Card>
      <CardHeader>
        <CardTitle>Generate a practice test</CardTitle>
        <CardDescription>Choose your subject and options — questions are sourced from real curriculum content.</CardDescription>
      </CardHeader>
      <CardContent>
        <form
          onSubmit={form.handleSubmit((values) => {
            curriculum.setSelection({
              subjectArea: values.subjectArea,
              educationLevel: values.educationLevel,
              gradeOrYear: values.gradeOrYear,
            });
            onSubmit(values);
          })}
          className="flex flex-col gap-5"
        >
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="flex flex-col gap-1.5">
              <Label>Subject</Label>
              <Controller
                control={form.control}
                name="subjectArea"
                render={({ field }) => (
                  <Select value={field.value} onValueChange={field.onChange}>
                    <SelectTrigger>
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
                )}
              />
            </div>

            <div className="flex flex-col gap-1.5">
              <Label>Education level</Label>
              <Controller
                control={form.control}
                name="educationLevel"
                render={({ field }) => (
                  <Select
                    value={field.value ?? undefined}
                    onValueChange={(value) => {
                      field.onChange(value);
                      form.setValue("gradeOrYear", null);
                    }}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Any level" />
                    </SelectTrigger>
                    <SelectContent>
                      {EDUCATION_LEVELS.map((level) => (
                        <SelectItem key={level} value={level}>
                          {EDUCATION_LEVEL_LABELS[level]}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                )}
              />
            </div>

            <div className="flex flex-col gap-1.5">
              <Label>Class</Label>
              <Controller
                control={form.control}
                name="gradeOrYear"
                render={({ field }) => (
                  <Select value={field.value ?? undefined} onValueChange={field.onChange} disabled={!educationLevel}>
                    <SelectTrigger>
                      <SelectValue placeholder={educationLevel ? "Any class" : "Select level first"} />
                    </SelectTrigger>
                    <SelectContent>
                      {gradeOptions.map((grade) => (
                        <SelectItem key={grade} value={grade}>
                          {grade}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                )}
              />
            </div>

            <div className="flex flex-col gap-1.5">
              <Label>Difficulty</Label>
              <Controller
                control={form.control}
                name="difficulty"
                render={({ field }) => (
                  <Select value={field.value} onValueChange={field.onChange}>
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="any">Any difficulty</SelectItem>
                      {DIFFICULTY_LEVELS.map((level) => (
                        <SelectItem key={level} value={level}>
                          {DIFFICULTY_LEVEL_LABELS[level]}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                )}
              />
            </div>

            <div className="flex flex-col gap-1.5">
              <Label htmlFor="numQuestions">Number of questions</Label>
              <Input
                id="numQuestions"
                type="number"
                min={1}
                max={50}
                {...form.register("numQuestions", { valueAsNumber: true, min: 1, max: 50 })}
              />
            </div>
          </div>

          <div className="flex flex-col gap-2">
            <Label>Question types (optional — leave blank for any)</Label>
            <Controller
              control={form.control}
              name="questionTypes"
              render={({ field }) => (
                <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
                  {ASSESSMENT_ITEM_TYPES.map((type) => (
                    <label key={type} className="flex items-center gap-2 text-sm">
                      <Checkbox
                        checked={field.value.includes(type)}
                        onCheckedChange={(checked) => {
                          field.onChange(checked ? [...field.value, type] : field.value.filter((t) => t !== type));
                        }}
                      />
                      {ASSESSMENT_ITEM_TYPE_LABELS[type]}
                    </label>
                  ))}
                </div>
              )}
            />
          </div>

          <Button type="submit" disabled={submitting} className="mt-2 w-fit">
            {submitting ? "Generating…" : "Generate test"}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
