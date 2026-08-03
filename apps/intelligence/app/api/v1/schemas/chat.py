"""
Request/response schemas for the chat/tutoring-adjacent v1 endpoints:
POST /chat, POST /chat/stream, POST /questions, POST /cbt/generate,
POST /cbt/submit, POST /revision, POST /lesson.

POST /chat, POST /questions, POST /revision, POST /cbt/generate, and
POST /cbt/submit are real — they mirror TutorService/CBTService's own
request/response shapes (see app.ai.skills.tutor / app.ai.skills.cbt).
POST /chat/stream and POST /lesson remain contract only (501 stub).

Enum fields that accept user input (subject_area, education_level,
difficulty, question_types) use ``normalise_str_enum`` so the frontend
can send either uppercase (``"SCIENCE"``) or lowercase (``"science"``)
and both parse to the same ``SubjectArea.SCIENCE`` value — no change
required on the client side.

Frontend contract notes
-----------------------
Every tutor response (ChatResponseData, QuestionResponseData,
RevisionResponseData) carries three fields the frontend needs for its UI
and state management at the **top level** — not buried in ``metadata``:

``request_id`` (str)
    UUID generated per request.  Pass it back in bug reports and logs;
    correlates with server-side structlog entries.

``conversation_id`` (str | None)
    Echo of ``ChatRequest.conversation_id`` so the frontend can build
    conversation threads without storing it separately.  ``None`` for
    single-turn endpoints (questions, revision).

``sources`` (list[CurriculumSourceData])
    The curriculum chunks the LLM was grounded on.  Empty when no
    documents are indexed in ChromaDB yet.  Structured for direct
    rendering: each item has ``cko_id``, ``subject``, ``topic``,
    ``grade``, ``score``, and a ``text_preview``.

``metadata`` is still included for debugging and observability but is
now typed via ``TutorMetadata`` — every key is documented and visible
in the OpenAPI schema.
"""

from __future__ import annotations

from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, Field

from app.api.v1.schemas._validators import normalise_str_enum
from app.knowledge.schemas.enums import (
    AssessmentItemType,
    DifficultyLevel,
    EducationLevel,
    SubjectArea,
)

# ── Reusable annotated types for enum fields that come from client input ───────
# These wrap Pydantic's normal enum coercion with a lowercase pre-pass so
# "SCIENCE", "Science", and "science" all resolve to SubjectArea.SCIENCE.
_SubjectArea = Annotated[SubjectArea, BeforeValidator(normalise_str_enum)]
_EducationLevel = Annotated[EducationLevel, BeforeValidator(normalise_str_enum)]
_DifficultyLevel = Annotated[DifficultyLevel, BeforeValidator(normalise_str_enum)]
_AssessmentItemType = Annotated[AssessmentItemType, BeforeValidator(normalise_str_enum)]


# ── Shared sub-models for tutor responses ─────────────────────────────────────

class CurriculumSourceData(BaseModel):
    """
    One curriculum chunk that was retrieved and used to ground the answer.

    Intended for direct rendering in the frontend's "Sources" panel.
    ``score`` is the cosine-similarity score (0–1); ``text_preview`` is
    the first ~200 characters of the CKO's retrieval text.
    """

    cko_id: str = Field(..., description="Canonical Knowledge Object identifier.")
    subject: str = Field(..., description="Subject area, e.g. 'biology'.")
    topic: str = Field(..., description="Topic name within the subject.")
    grade: str = Field(..., description="Grade or year level, e.g. 'S2'.")
    score: float = Field(..., ge=0.0, le=1.0, description="Retrieval similarity score (0–1).")
    text_preview: str = Field(
        ...,
        description="First ~200 characters of the matched curriculum content.",
    )


class TutorMetadata(BaseModel):
    """
    Structured metadata about how a tutor response was produced.

    Typed (not ``dict[str,Any]``) so it appears in the OpenAPI schema
    with documented field names — the frontend can rely on these keys
    being present and having stable types.
    """

    request_id: str = Field(..., description="UUID for this request — use in bug reports.")
    intent: str = Field(..., description="AI orchestrator intent, always 'tutor' for this endpoint.")
    skill_name: str = Field(..., description="Skill that handled the request, always 'tutor_skill'.")
    prompt_template_id: str | None = Field(default=None)

    # Retrieval
    retrieved_count: int = Field(..., ge=0, description="Number of curriculum chunks retrieved.")
    source_cko_ids: list[str] = Field(
        default_factory=list,
        description="CKO IDs used for RAG grounding — same items as the top-level ``sources`` list.",
    )

    # LLM
    llm_provider: str = Field(..., description="LLM provider name, e.g. 'huggingface'.")
    llm_model: str = Field(..., description="Model name, e.g. 'Qwen/Qwen3-8B-Instruct'.")
    llm_finish_reason: str | None = Field(default=None)
    prompt_tokens_estimated: int = Field(..., ge=0)
    prompt_tokens_actual: int | None = Field(default=None)
    completion_tokens_actual: int | None = Field(default=None)
    prompt_preview: str = Field(
        default="",
        description="First 500 chars of the prompt sent to the LLM — for debugging only.",
    )

    # Quality
    rubric_code: str = Field(..., description="Evaluator rubric identifier.")
    rubric_score: float = Field(..., ge=0.0, le=100.0, description="Raw rubric score (0–100).")
    response_is_structured: bool = Field(
        ...,
        description="True when the LLM returned valid structured JSON; False when it degraded to plain text.",
    )

    # Session
    session_id: str | None = Field(default=None, description="Learning session ID if a session was provided.")


class ChatRequest(BaseModel):
    """
    A single chat/tutor turn.

    Field names match this codebase's established convention
    (``text``/``grade_or_year``, the same names ``TutorRequest``,
    ``AIRequest``, and ``StudentContext`` already use) rather than the
    task brief's informal wording ("question"/"class") — one naming
    convention throughout, not two.
    """

    model_config = {"str_strip_whitespace": True}

    text: str = Field(..., min_length=1, description="The student's question or message.")
    student_id: str | None = Field(default=None)
    conversation_id: str | None = Field(
        default=None,
        description="Pass an existing conversation ID to continue a thread; omit to start a new one.",
    )
    subject_area: _SubjectArea | None = Field(default=None)
    topic_code: str | None = Field(default=None)
    grade_or_year: str | None = Field(default=None, description="e.g. 'P5', 'S1' — the task brief's 'class'.")
    education_level: _EducationLevel | None = Field(default=None)
    curriculum_version_id: str | None = Field(default=None)


class ChatResponseData(BaseModel):
    """
    A completed tutor response.

    The three fields ``request_id``, ``conversation_id``, and ``sources``
    are promoted to the top level so the frontend can access them without
    drilling into ``metadata``.
    """

    # Core answer fields
    answer: str = Field(..., description="The tutor's full answer in plain language.")
    key_points: list[str] = Field(default_factory=list, description="Short bullet-point summary.")
    examples: list[str] = Field(default_factory=list, description="Worked examples or illustrations.")
    practice_questions: list[str] = Field(default_factory=list, description="Follow-up questions the student can try.")
    learning_outcomes: list[str] = Field(default_factory=list, description="Which curriculum outcomes this addresses.")

    # Quality signal
    confidence: float = Field(..., ge=0.0, le=1.0, description="Evaluator confidence score (0–1).")

    # Frontend state management fields
    request_id: str = Field(..., description="UUID for this request — use for tracing and bug reports.")
    conversation_id: str | None = Field(
        default=None,
        description="Echo of the request's conversation_id — use to track multi-turn threads.",
    )
    sources: list[CurriculumSourceData] = Field(
        default_factory=list,
        description="Curriculum chunks the answer was grounded on. Empty if no knowledge is indexed.",
    )

    # Structured observability (typed — visible in OpenAPI)
    metadata: TutorMetadata = Field(..., description="Structured metadata about how this response was produced.")


class ChatStreamRequest(ChatRequest):
    """
    Same shape as ``ChatRequest`` today. Kept as its own model (rather than
    a type alias) since a real streaming implementation may eventually need
    stream-specific fields (e.g. a client-supplied stream id) without
    changing ``ChatRequest`` itself.
    """


class QuestionRequest(BaseModel):
    """A direct, single-turn question (no conversation state)."""

    model_config = {"str_strip_whitespace": True}

    text: str = Field(..., min_length=1)
    subject_area: _SubjectArea | None = Field(default=None)
    topic_code: str | None = Field(default=None)
    grade_or_year: str | None = Field(default=None, description="e.g. 'P5', 'S1'.")
    education_level: _EducationLevel | None = Field(default=None)
    curriculum_version_id: str | None = Field(default=None)


class QuestionResponseData(BaseModel):
    """
    Response for a direct, single-turn question.

    Same enriched contract as ``ChatResponseData``.  ``conversation_id``
    is always ``None`` because the questions endpoint is single-turn only.
    """

    answer: str = Field(..., description="The tutor's full answer in plain language.")
    key_points: list[str] = Field(default_factory=list)
    examples: list[str] = Field(default_factory=list)
    practice_questions: list[str] = Field(default_factory=list)
    learning_outcomes: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    request_id: str = Field(..., description="UUID for this request.")
    conversation_id: str | None = Field(default=None, description="Always None for single-turn questions.")
    sources: list[CurriculumSourceData] = Field(default_factory=list)
    metadata: TutorMetadata = Field(..., description="Structured metadata about how this response was produced.")


class CBTGenerateRequest(BaseModel):
    """Parameters for generating a computer-based test — mirrors ``app.ai.skills.cbt.models.models.CBTRequest``."""

    model_config = {"str_strip_whitespace": True}

    subject_area: _SubjectArea
    topic_code: str | None = Field(default=None)
    grade_or_year: str | None = Field(default=None, description="e.g. 'P5', 'S1' — the task brief's 'class'.")
    education_level: _EducationLevel | None = Field(default=None)
    curriculum_version_id: str | None = Field(default=None)
    num_questions: int = Field(default=10, ge=1, le=50)
    difficulty: _DifficultyLevel | None = Field(default=None, description="Omit to match any difficulty.")
    question_types: list[_AssessmentItemType] | None = Field(default=None, description="Omit to match any item type.")


class CBTQuestionData(BaseModel):
    """One student-facing question — never includes the correct answer or explanation."""

    question_id: str
    question: str
    item_type: AssessmentItemType
    difficulty: DifficultyLevel
    options: list[str] = Field(default_factory=list)
    marks: int


class CBTGenerateResponseData(BaseModel):
    """A generated computer-based test — mirrors ``app.ai.skills.cbt.models.models.CBTResponse``."""

    cbt_id: str
    subject_area: SubjectArea
    topic_code: str | None = Field(default=None)
    questions: list[CBTQuestionData] = Field(default_factory=list)
    total_marks: int = Field(default=0)
    metadata: dict[str, Any] = Field(default_factory=dict)


class CBTAnswerData(BaseModel):
    """One submitted answer to one question."""

    model_config = {"str_strip_whitespace": True}

    question_id: str = Field(..., min_length=1)
    submitted_answer: str = Field(..., min_length=1)


class CBTSubmitRequest(BaseModel):
    """A student's full set of answers to one generated test."""

    model_config = {"str_strip_whitespace": True}

    cbt_id: str = Field(..., min_length=1)
    answers: list[CBTAnswerData] = Field(default_factory=list)


class CBTQuestionResultData(BaseModel):
    """The marked outcome for one question, including the correct answer and explanation."""

    question_id: str
    question: str
    submitted_answer: str | None
    correct_answer: str
    is_correct: bool
    marks_awarded: int
    marks_possible: int
    explanation: str


class CBTSubmitResponseData(BaseModel):
    """The fully marked outcome for one submission — mirrors ``app.ai.skills.cbt.models.models.CBTResult``."""

    cbt_id: str
    total_marks_awarded: int
    total_marks_possible: int
    score_percentage: float
    results: list[CBTQuestionResultData] = Field(default_factory=list)


class RevisionRequest(BaseModel):
    """Parameters for a revision/summary request."""

    model_config = {"str_strip_whitespace": True}

    text: str = Field(
        default="",
        description="Optional specific question or area to revise. Leave blank to revise the whole topic.",
    )
    subject_area: _SubjectArea
    topic_code: str | None = Field(default=None)
    grade_or_year: str | None = Field(default=None)
    education_level: _EducationLevel | None = Field(default=None)
    curriculum_version_id: str | None = Field(default=None)


class RevisionResponseData(BaseModel):
    """
    A revision summary.

    Same enriched contract as ``ChatResponseData``.  ``conversation_id``
    is always ``None`` because revision is single-turn.
    """

    answer: str = Field(..., description="The revision summary in plain language.")
    key_points: list[str] = Field(default_factory=list)
    examples: list[str] = Field(default_factory=list)
    practice_questions: list[str] = Field(default_factory=list)
    learning_outcomes: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    request_id: str = Field(..., description="UUID for this request.")
    conversation_id: str | None = Field(default=None, description="Always None for revision requests.")
    sources: list[CurriculumSourceData] = Field(default_factory=list)
    metadata: TutorMetadata = Field(..., description="Structured metadata about how this response was produced.")


class LessonRequest(BaseModel):
    """Parameters for a lesson-plan generation request."""

    model_config = {"str_strip_whitespace": True}

    subject_area: _SubjectArea
    topic_code: str | None = Field(default=None)
    grade_or_year: str | None = Field(default=None)
    duration_minutes: int = Field(default=40, ge=5, le=240)
    education_level: _EducationLevel | None = Field(default=None)


class LessonResponseData(BaseModel):
    """What a generated lesson plan will eventually return."""

    lesson_plan: str
    source_cko_ids: list[str] = Field(default_factory=list)
