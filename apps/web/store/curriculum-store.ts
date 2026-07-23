import { create } from "zustand";
import { persist } from "zustand/middleware";

import type { EducationLevel, SubjectArea } from "@/types/curriculum";

/**
 * The learner's current curriculum scope — shared across the Tutor, CBT,
 * and Knowledge pages so a selection made on one carries into the next,
 * matching the success-criteria flow ("Selects Primary / P6 / Science")
 * feeding straight into "Asks... What is photosynthesis?".
 */

interface CurriculumSelection {
  educationLevel: EducationLevel | null;
  gradeOrYear: string | null;
  subjectArea: SubjectArea | null;
  topicCode: string | null;
  curriculumVersionId: string | null;
}

interface CurriculumState extends CurriculumSelection {
  setSelection: (selection: Partial<CurriculumSelection>) => void;
  reset: () => void;
}

const initialSelection: CurriculumSelection = {
  educationLevel: null,
  gradeOrYear: null,
  subjectArea: null,
  topicCode: null,
  curriculumVersionId: null,
};

export const useCurriculumStore = create<CurriculumState>()(
  persist(
    (set) => ({
      ...initialSelection,
      setSelection: (selection) => set((state) => ({ ...state, ...selection })),
      reset: () => set(initialSelection),
    }),
    { name: "ueie-curriculum" },
  ),
);
