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

// ── Tutor sub-models ───────────────────────────────────────────────────────
//
// These mirror the backend's CurriculumSourceData and TutorMetadata Pydantic
// models (app/api/v1/schemas/chat.py).  Every field is required unless
// explicitly marked optional — the backend always sends them.

/**
 * One curriculum chunk that was retrieved and used to ground the answer.
 * Rendered in the TutorResponseCard "Curriculum Sources" panel.
 * Mirrors backend CurriculumSourceData.
 */
export interface CurriculumSourceData {
  /** Canonical Knowledge Object identifier. */
  cko_id: string;
  /** Subject area string, e.g. "biology". */
  subject: string;
  /** Topic name within the subject. */
  topic: string;
  /** Grade or year level, e.g. "S2". */
  grade: string;
  /** Cosine-similarity retrieval score (0–1). Higher = more relevant. */
  score: number;
  /** First ~200 characters of the matched curriculum content. */
  text_preview: string;
}

/**
 * Structured observability metadata about how a tutor response was produced.
 * Mirrors backend TutorMetadata.  For developer/debug use only — not for
 * end-user display.
 */
export interface TutorMetadata {
  /** UUID for this request — use in bug reports and server-log correlation. */
  request_id: string;
  /** AI orchestrator intent — always "tutor" for the /chat endpoint. */
  intent: string;
  /** Skill that handled the request — always "tutor_skill". */
  skill_name: string;
  prompt_template_id: string | null;
  /** Number of curriculum chunks retrieved from ChromaDB. 0 = empty knowledge store. */
  retrieved_count: number;
  /** CKO IDs used for RAG grounding — same items as the top-level `sources` list. */
  source_cko_ids: string[];
  /** LLM provider name, e.g. "huggingface". */
  llm_provider: string;
  /** Model name, e.g. "Qwen/Qwen3-8B-Instruct". */
  llm_model: string;
  llm_finish_reason: string | null;
  prompt_tokens_estimated: number;
  prompt_tokens_actual: number | null;
  completion_tokens_actual: number | null;
  /** First 500 chars of the prompt sent to the LLM — debug only. */
  prompt_preview: string;
  /** Evaluator rubric identifier, e.g. "tutor-response-v1". */
  rubric_code: string;
  /** Raw evaluator score (0–100). */
  rubric_score: number;
  /** True when the LLM returned valid structured JSON; false = plain-text fallback. */
  response_is_structured: boolean;
  session_id: string | null;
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

/**
 * Complete tutor response from POST /api/v1/chat (and /questions, /revision).
 * Mirrors backend ChatResponseData / QuestionResponseData / RevisionResponseData.
 *
 * The three fields `request_id`, `conversation_id`, and `sources` are
 * promoted to the top level by the backend so the frontend can access them
 * without drilling into `metadata`.
 */
export interface ChatResponseData {
  /** Full answer in plain language — rendered via MarkdownRenderer. */
  answer: string;
  key_points: string[];
  examples: string[];
  practice_questions: string[];
  learning_outcomes: string[];
  /** Evaluator confidence score (0–1). */
  confidence: number;
  /** UUID for this request — use for tracing. Mirrors metadata.request_id. */
  request_id: string;
  /** Echo of the request's conversation_id. null for single-turn endpoints. */
  conversation_id: string | null;
  /** Curriculum chunks used to ground the answer. Empty when no knowledge is indexed. */
  sources: CurriculumSourceData[];
  /** Structured observability — for developer tools, not end-user UI. */
  metadata: TutorMetadata;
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
