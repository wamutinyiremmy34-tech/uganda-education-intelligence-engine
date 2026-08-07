/**
 * TypeScript mirrors of the backend's Pydantic API v1 schemas
 * (apps/intelligence/app/api/v1/schemas/chat.py, responses/responses.py).
 *
 * Keep these in lockstep with the backend by hand — there is no shared
 * codegen between the two apps in this monorepo yet. Field names and
 * shapes below are copied field-for-field from the Pydantic models they
 * mirror; if the backend schema changes, update here too.
 */

import type { AssessmentItemType, CKOStatus, DifficultyLevel, EducationLevel, SubjectArea } from "./curriculum";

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
// POST /api/v1/search remains a 501 stub (SearchRequest/SearchResultItem/
// SearchResponseData below reflect its intended future contract). POST
// /api/v1/search/semantic is REAL — see SemanticSearchRequest /
// SemanticSearchResponseData further down, which mirror its actual current
// response shape (app/api/v1/schemas/search.py). These are two different
// backend Pydantic models with the same class names on the backend but
// different intended consumers; kept as separate TS interfaces here to
// avoid perpetuating the mismatch between this file's pre-existing
// SearchResultItem/SearchResponseData (built against an earlier draft of
// the schema) and what the backend actually returns today.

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

// ── Acquisition jobs (GET /api/v1/knowledge/jobs, /jobs/{id}, POST /jobs/{id}/retry) ─
// Mirrors app/api/v1/schemas/knowledge.py's AcquisitionJobData / KnowledgeJobListResponseData.
// These are document-processing pipeline jobs (PDF/DOCX/TXT/Markdown ingestion) —
// distinct from bulk-JSON-import runs (see ImportReportData below), which the
// backend does not persist.

export type AcquisitionJobStatus =
  | "uploaded"
  | "validated"
  | "extracted"
  | "cleaned"
  | "detected"
  | "generated"
  | "pending_review"
  | "approved"
  | "embedded"
  | "published"
  | "archived"
  | "failed";

export interface AcquisitionJobData {
  job_id: string;
  batch_id: string | null;
  status: string;
  filename: string;
  detected_format: string | null;
  cko_ids: string[];
  quality_score: number | null;
  quality_passed: boolean | null;
  errors: string[];
  warnings: string[];
  created_at: string;
  updated_at: string;
}

export interface KnowledgeJobListResponseData {
  jobs: AcquisitionJobData[];
  total: number;
}

// ── Bulk JSON Import (POST /api/v1/knowledge/import-json) ──────────────────
// Mirrors app/knowledge/bulk_import/models.py's ImportOutcome / ImportItemResult
// / ImportReport (ImportReportData on the backend is a bare subclass — identical shape).
// Every run is now persisted — see ImportJobRecordData below.

export type ImportOutcome =
  | "imported"
  | "duplicate"
  | "invalid"
  | "embedding_failed"
  | "indexing_failed"
  | "database_failed";

export interface ImportItemResult {
  source_name: string;
  cko_id: string | null;
  outcome: ImportOutcome;
  detail: string | null;
}

export interface ImportReportData {
  success: boolean;
  total_files: number;
  imported: number;
  duplicates: number;
  invalid: number;
  embedding_failures: number;
  indexing_failures: number;
  database_failures: number;
  duration_seconds: number;
  average_processing_time_seconds: number;
  imported_cko_ids: string[];
  items: ImportItemResult[];
}

// ── Semantic search (POST /api/v1/search/semantic) — REAL ──────────────────
// Mirrors app/api/v1/schemas/search.py's SemanticSearchRequest / SearchResultItem
// / SearchResponseData exactly, as the backend implements them today.

export interface SemanticSearchRequest {
  query: string;
  subject_area?: SubjectArea | null;
  topic_code?: string | null;
  top_k?: number;
}

/** One retrieved CKO, ranked by cosine similarity. Mirrors backend SearchResultItem. */
export interface RetrievedChunk {
  cko_id: string;
  display_title: string;
  score: number;
}

/** Mirrors backend SearchResponseData as returned by /search/semantic specifically. */
export interface SemanticSearchResponseData {
  query: string;
  results: RetrievedChunk[];
}

// ── Knowledge listing/detail/mutation (GET/PATCH/DELETE /api/v1/knowledge, ──
// /api/v1/knowledge/{id}, POST /{id}/reindex, DELETE /{id}/vector) — REAL,
// super_administrator-gated. Mirrors app/api/v1/schemas/knowledge.py.

export interface KnowledgeListItem {
  cko_id: string;
  display_title: string;
  subject_area: SubjectArea;
  education_level: EducationLevel;
  grade_or_year: string;
  topic_name: string;
  status: CKOStatus;
  tags: string[];
  is_verified: boolean;
  curriculum_version_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface KnowledgeCurriculumInfo {
  curriculum_code: string;
  curriculum_name: string;
  curriculum_authority: string;
  curriculum_year: number;
  topic_code: string;
  topic_name: string;
}

export interface KnowledgeSourceInfo {
  source: string | null;
  source_page: string | null;
  curriculum_code: string | null;
  created_by: string;
}

export interface KnowledgeDetailResponseData {
  cko_id: string;
  display_title: string;
  subject_area: SubjectArea;
  education_level: EducationLevel;
  grade_or_year: string;
  topic_name: string;
  status: CKOStatus;
  version: string;
  tags: string[];
  language: string;
  is_verified: boolean;
  curriculum_version_id: string | null;
  created_at: string;
  updated_at: string;
  curriculum: KnowledgeCurriculumInfo;
  source: KnowledgeSourceInfo;
  is_indexed: boolean;
  knowledge_content_block_count: number;
  assessment_item_count: number;
}

/** Request body for PATCH /api/v1/knowledge/{id} — metadata-only, every field optional. */
export interface KnowledgeUpdateRequest {
  tags?: string[];
  is_verified?: boolean;
  source?: string;
  source_page?: string;
  curriculum_code?: string;
  language?: string;
  status?: CKOStatus;
}

export interface KnowledgeDeleteResponseData {
  cko_id: string;
  deleted_from_repository: boolean;
  deleted_from_vector_store: boolean;
}

export interface KnowledgeReindexResponseData {
  cko_id: string;
  status: string;
}

export interface KnowledgeVectorRemoveResponseData {
  cko_id: string;
  removed_from_vector_store: boolean;
}

// ── Vector store statistics (GET /api/v1/knowledge/vector/statistics) ──────

export interface VectorStatisticsResponseData {
  collection_name: string;
  embedding_model: string;
  dimensions: number;
  vector_count: number;
  repository_count: number;
  disk_usage_bytes: number | null;
  healthy: boolean;
  last_indexed_at: null;
}

// ── Persisted bulk-import run history (GET /api/v1/knowledge/import-history ─
// (/{id})) — mirrors app/knowledge/bulk_import/history/models.py's ImportJobRecord.

export interface ImportJobRecordData {
  import_job_id: string;
  source_label: string;
  created_by: string;
  created_at: string;
  report: ImportReportData;
}

// ── Knowledge base analytics (GET /api/v1/knowledge/analytics) ─────────────

export interface KnowledgeAnalyticsTimePoint {
  date: string;
  count: number;
}

export interface KnowledgeAnalyticsResponseData {
  total_ckos: number;
  knowledge_growth: KnowledgeAnalyticsTimePoint[];
  imports_per_day: KnowledgeAnalyticsTimePoint[];
  subjects_distribution: Record<string, number>;
  topics_distribution: Record<string, number>;
  grades_distribution: Record<string, number>;
  knowledge_types_distribution: Record<string, number>;
  duplicate_rate: number | null;
  embedding_success_rate: number | null;
  repository_size_bytes: number | null;
  average_retrieval_count: null;
  average_confidence: null;
}

// ── Live knowledge acquisition/import settings (GET /api/v1/knowledge/settings) ─

export interface KnowledgeSettingsResponseData {
  import_embedding_batch_size: number;
  max_import_files_per_request: number;
  max_import_zip_uncompressed_bytes: number;
  max_import_file_uncompressed_bytes: number;
  max_import_zip_entry_count: number;
  duplicate_detection_mode: string;
  rate_limit_upload: string;
  rate_limit_import: string;
  rate_limit_default: string;
  auto_embedding_enabled: boolean;
  auto_indexing_enabled: boolean;
}

// ── Pagination envelope ──────────────────────────────────────────────────────
// Mirrors app/api/v1/responses/responses.py's PaginationMeta / PaginationResponse.

export interface PaginationMeta {
  page: number;
  page_size: number;
  total_items: number;
  total_pages: number;
}

export interface PaginationResponse<T> {
  success: boolean;
  data: T[];
  pagination: PaginationMeta;
}
