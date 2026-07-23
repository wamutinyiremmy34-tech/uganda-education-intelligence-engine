/**
 * TypeScript mirrors of the backend's Pydantic API v1 schemas
 * (apps/intelligence/app/api/v1/schemas/chat.py, responses/responses.py).
 *
 * Keep these in lockstep with the backend by hand — there is no shared
 * codegen between the two apps in this monorepo yet. Field names and
 * shapes below are copied field-for-field from the Pydantic models they
 * mirror; if the backend schema changes, update here too.
 */

import type { AssessmentItemType, DifficultyLevel, EducationLevel, SubjectArea } from "./curriculum";

// ── Envelopes ──────────────────────────────────────────────────────────────

export interface SuccessResponse<T> {
  success: true;
  data: T;
}

export interface ErrorDetail {
  code: string;
  message: string;
  details: unknown;
}

export interface ErrorResponse {
  error: ErrorDetail;
}

// ── Chat / Tutor (POST /api/v1/chat) ────────────────────────────────────────

export interface ChatRequest {
  text: string;
  student_id?: string | null;
  conversation_id?: string | null;
  subject_area?: SubjectArea | null;
  topic_code?: string | null;
  grade_or_year?: string | null;
  education_level?: EducationLevel | null;
  curriculum_version_id?: string | null;
}

export interface ChatResponseData {
  answer: string;
  key_points: string[];
  examples: string[];
  practice_questions: string[];
  learning_outcomes: string[];
  confidence: number;
  metadata: Record<string, unknown>;
}

export interface ConversationTurn {
  id: string;
  role: "student" | "tutor";
  text: string;
  createdAt: string;
  response?: ChatResponseData;
  isError?: boolean;
}

// ── CBT (POST /api/v1/cbt/generate, POST /api/v1/cbt/submit) ───────────────

export interface CBTGenerateRequest {
  subject_area: SubjectArea;
  topic_code?: string | null;
  grade_or_year?: string | null;
  education_level?: EducationLevel | null;
  curriculum_version_id?: string | null;
  num_questions: number;
  difficulty?: DifficultyLevel | null;
  question_types?: AssessmentItemType[] | null;
}

export interface CBTQuestionData {
  question_id: string;
  question: string;
  item_type: AssessmentItemType;
  difficulty: DifficultyLevel;
  options: string[];
  marks: number;
}

export interface CBTGenerateResponseData {
  cbt_id: string;
  subject_area: SubjectArea;
  topic_code: string | null;
  questions: CBTQuestionData[];
  total_marks: number;
  metadata: Record<string, unknown>;
}

export interface CBTAnswerData {
  question_id: string;
  submitted_answer: string;
}

export interface CBTSubmitRequest {
  cbt_id: string;
  answers: CBTAnswerData[];
}

export interface CBTQuestionResultData {
  question_id: string;
  question: string;
  submitted_answer: string | null;
  correct_answer: string;
  is_correct: boolean;
  marks_awarded: number;
  marks_possible: number;
  explanation: string;
}

export interface CBTSubmitResponseData {
  cbt_id: string;
  total_marks_awarded: number;
  total_marks_possible: number;
  score_percentage: number;
  results: CBTQuestionResultData[];
}

// ── Knowledge search (POST /api/v1/search, /api/v1/search/semantic) ────────
// Contract-only on the backend today (501) — shapes kept ready for when the
// route is implemented, matching app/api/v1/schemas/search.py's field names.

export interface SearchRequest {
  query: string;
  subject_area?: SubjectArea | null;
  education_level?: EducationLevel | null;
  grade_or_year?: string | null;
  topic_code?: string | null;
  curriculum_version_id?: string | null;
}

export interface SearchResultItem {
  cko_id: string;
  title: string;
  subject_area: SubjectArea;
  topic_code: string;
  topic_name: string;
  education_level: EducationLevel;
  grade_or_year: string;
  score?: number;
}

export interface SearchResponseData {
  results: SearchResultItem[];
  total: number;
}

// ── Admin / Knowledge ingestion (real — see app/api/v1/knowledge/routes.py) ─

export interface KnowledgeUploadResponseData {
  document_id: string;
  filename: string;
  status: string;
}

export interface KnowledgeProcessResponseData {
  document_id: string;
  status: string;
  cko_ids: string[];
  quality_score: number | null;
  quality_passed: boolean | null;
  warnings: string[];
  errors: string[];
}

// ── Knowledge statistics (GET /api/v1/knowledge/statistics) ────────────────

export interface QualitySummaryReport {
  total: number;
  passed: number;
  failed: number;
  average_overall_score: number;
  average_extraction_score: number;
  average_classification_score: number;
  average_metadata_score: number;
}

export interface FailedDocumentSummary {
  job_id: string;
  filename: string;
  status: string;
  errors: string[];
}

export interface KnowledgeStatisticsResponseData {
  documents_processed: number;
  ckos_generated: number;
  subjects_detected: Record<string, number>;
  classes_detected: Record<string, number>;
  exact_duplicate_file_groups: number;
  near_duplicate_ckos_flagged: number;
  quality_distribution: QualitySummaryReport;
  embedded_count: number;
  not_yet_embedded_count: number;
  failed_documents: FailedDocumentSummary[];
}
