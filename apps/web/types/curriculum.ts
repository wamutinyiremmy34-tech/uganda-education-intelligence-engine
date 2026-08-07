/**
 * Curriculum enums — mirror app.knowledge.schemas.enums exactly (same
 * string values the backend serialises, since these are Python StrEnums).
 * Do not add values here without adding them backend-side first.
 */

export const SUBJECT_AREAS = [
  "mathematics",
  "english",
  "science",
  "social_studies",
  "ict",
  "kiswahili",
  "religious_education",
  "physical_education",
  "agriculture",
  "arts_and_crafts",
  "music",
  "home_economics",
  "commerce",
  "history",
  "geography",
  "biology",
  "chemistry",
  "physics",
  "other",
] as const;
export type SubjectArea = (typeof SUBJECT_AREAS)[number];

export const EDUCATION_LEVELS = [
  "nursery",
  "primary",
  "lower_secondary",
  "upper_secondary",
  "tertiary",
  "vocational",
] as const;
export type EducationLevel = (typeof EDUCATION_LEVELS)[number];

export const DIFFICULTY_LEVELS = ["remember", "understand", "apply", "analyse", "evaluate", "create"] as const;
export type DifficultyLevel = (typeof DIFFICULTY_LEVELS)[number];

export const CKO_STATUSES = ["draft", "under_review", "approved", "published", "deprecated"] as const;
export type CKOStatus = (typeof CKO_STATUSES)[number];

export const ASSESSMENT_ITEM_TYPES = [
  "multiple_choice",
  "true_false",
  "short_answer",
  "long_answer",
  "fill_in_the_blank",
  "matching",
  "ordering",
  "diagram_labelling",
  "calculation",
] as const;
export type AssessmentItemType = (typeof ASSESSMENT_ITEM_TYPES)[number];

/** Human-readable labels for select inputs — keeps display strings out of page components. */
export const SUBJECT_AREA_LABELS: Record<SubjectArea, string> = {
  mathematics: "Mathematics",
  english: "English",
  science: "Science",
  social_studies: "Social Studies",
  ict: "ICT",
  kiswahili: "Kiswahili",
  religious_education: "Religious Education",
  physical_education: "Physical Education",
  agriculture: "Agriculture",
  arts_and_crafts: "Arts & Crafts",
  music: "Music",
  home_economics: "Home Economics",
  commerce: "Commerce",
  history: "History",
  geography: "Geography",
  biology: "Biology",
  chemistry: "Chemistry",
  physics: "Physics",
  other: "Other",
};

export const EDUCATION_LEVEL_LABELS: Record<EducationLevel, string> = {
  nursery: "Nursery",
  primary: "Primary",
  lower_secondary: "Lower Secondary (O-Level)",
  upper_secondary: "Upper Secondary (A-Level)",
  tertiary: "Tertiary",
  vocational: "Vocational",
};

export const CKO_STATUS_LABELS: Record<CKOStatus, string> = {
  draft: "Draft",
  under_review: "Under Review",
  approved: "Approved",
  published: "Published",
  deprecated: "Deprecated",
};

export const DIFFICULTY_LEVEL_LABELS: Record<DifficultyLevel, string> = {
  remember: "Remember",
  understand: "Understand",
  apply: "Apply",
  analyse: "Analyse",
  evaluate: "Evaluate",
  create: "Create",
};

export const ASSESSMENT_ITEM_TYPE_LABELS: Record<AssessmentItemType, string> = {
  multiple_choice: "Multiple Choice",
  true_false: "True / False",
  short_answer: "Short Answer",
  long_answer: "Long Answer",
  fill_in_the_blank: "Fill in the Blank",
  matching: "Matching",
  ordering: "Ordering",
  diagram_labelling: "Diagram Labelling",
  calculation: "Calculation",
};

/** Grade/year options grouped by education level, for the class selector. */
export const GRADE_OPTIONS_BY_LEVEL: Record<EducationLevel, string[]> = {
  nursery: ["Baby Class", "Middle Class", "Top Class"],
  primary: ["P1", "P2", "P3", "P4", "P5", "P6", "P7"],
  lower_secondary: ["S1", "S2", "S3", "S4"],
  upper_secondary: ["S5", "S6"],
  tertiary: ["Year 1", "Year 2", "Year 3", "Year 4"],
  vocational: ["Year 1", "Year 2"],
};
