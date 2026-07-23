"""
Request/response schemas for the chat/tutoring-adjacent v1 endpoints:
POST /chat, POST /chat/stream, POST /questions, POST /cbt/generate,
POST /cbt/submit, POST /revision, POST /lesson.

POST /chat, POST /cbt/generate, and POST /cbt/submit are real — they
mirror TutorService/CBTService's own request/response shapes (see
app.ai.skills.tutor / app.ai.skills.cbt). POST /chat/stream, POST
/questions, POST /revision, and POST /lesson remain contract only; no
route backs them yet.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from app.knowledge.schemas.enums import (
    AssessmentItemType,
    DifficultyLevel,
    EducationLevel,
    SubjectArea,
)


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
    conversation_id: str | None = Field(default=None)
    subject_area: SubjectArea | None = Field(default=None)
    topic_code: str | None = Field(default=None)
    grade_or_year: str | None = Field(default=None, description="e.g. 'P5', 'S1' — the task brief's 'class'.")
    education_level: EducationLevel | None = Field(default=None)
    curriculum_version_id: str | None = Field(default=None)


class ChatResponseData(BaseModel):
    """A completed tutor response — mirrors ``app.ai.skills.tutor.models.models.TutorResponse``."""

    answer: str
    key_points: list[str] = Field(default_factory=list)
    examples: list[str] = Field(default_factory=list)
    practice_questions: list[str] = Field(default_factory=list)
    learning_outcomes: list[str] = Field(default_factory=list)
    confidence: float = Field(..., ge=0.0, le=1.0)
    metadata: dict[str, Any] = Field(default_factory=dict)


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
    subject_area: SubjectArea | None = Field(default=None)
    topic_code: str | None = Field(default=None)


class QuestionResponseData(BaseModel):
    """What a completed answer will eventually return."""

    answer: str
    source_cko_ids: list[str] = Field(default_factory=list)


class CBTGenerateRequest(BaseModel):
    """Parameters for generating a computer-based test — mirrors ``app.ai.skills.cbt.models.models.CBTRequest``."""

    model_config = {"str_strip_whitespace": True}

    subject_area: SubjectArea
    topic_code: str | None = Field(default=None)
    grade_or_year: str | None = Field(default=None, description="e.g. 'P5', 'S1' — the task brief's 'class'.")
    education_level: EducationLevel | None = Field(default=None)
    curriculum_version_id: str | None = Field(default=None)
    num_questions: int = Field(default=10, ge=1, le=50)
    difficulty: DifficultyLevel | None = Field(default=None, description="Omit to match any difficulty.")
    question_types: list[AssessmentItemType] | None = Field(default=None, description="Omit to match any item type.")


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

    subject_area: SubjectArea
    topic_code: str | None = Field(default=None)


class RevisionResponseData(BaseModel):
    """What a completed revision summary will eventually return."""

    summary: str
    source_cko_ids: list[str] = Field(default_factory=list)


class LessonRequest(BaseModel):
    """Parameters for a lesson-plan generation request."""

    model_config = {"str_strip_whitespace": True}

    subject_area: SubjectArea
    topic_code: str | None = Field(default=None)
    grade_or_year: str | None = Field(default=None)
    duration_minutes: int = Field(default=40, ge=5, le=240)


class LessonResponseData(BaseModel):
    """What a generated lesson plan will eventually return."""

    lesson_plan: str
    source_cko_ids: list[str] = Field(default_factory=list)
