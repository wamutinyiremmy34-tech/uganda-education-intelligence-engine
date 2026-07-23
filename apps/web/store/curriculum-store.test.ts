import { beforeEach, describe, expect, it } from "vitest";

import { useCurriculumStore } from "./curriculum-store";

describe("useCurriculumStore", () => {
  beforeEach(() => {
    useCurriculumStore.getState().reset();
  });

  it("starts with no selection", () => {
    const state = useCurriculumStore.getState();
    expect(state.subjectArea).toBeNull();
    expect(state.educationLevel).toBeNull();
    expect(state.gradeOrYear).toBeNull();
  });

  it("setSelection merges a partial update without clearing other fields", () => {
    useCurriculumStore.getState().setSelection({ subjectArea: "science" });
    useCurriculumStore.getState().setSelection({ educationLevel: "primary" });

    const state = useCurriculumStore.getState();
    expect(state.subjectArea).toBe("science");
    expect(state.educationLevel).toBe("primary");
  });

  it("reset clears every field back to null", () => {
    useCurriculumStore.getState().setSelection({ subjectArea: "science", gradeOrYear: "P6" });

    useCurriculumStore.getState().reset();

    const state = useCurriculumStore.getState();
    expect(state.subjectArea).toBeNull();
    expect(state.gradeOrYear).toBeNull();
  });
});
