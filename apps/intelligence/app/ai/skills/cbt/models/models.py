"""
CBT (Computer-Based Test) Skill data models.

    CBTRequest         — what comes in: curriculum scope + generation options
    CBTQuestion         — one student-facing question (no answer/explanation)
    CBTResponse         — a generated test: questions + total marks
    CBTAnswer/CBTSubmission — a student's answers to one generated test
    CBTQuestionResult/CBTResult — the marked outcome, with explanations

Every question is sourced from ``AssessmentItem``s already authored on
CKOs in the Knowledge Repository (see
``app.knowledge.schemas.content.AssessmentItem``) — nothing here invents
question content. See ``app/ai/skills/cbt/README.md`` for why this skill
deliberately does not call an LLM to generate assessment content.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from app.knowledge.schemas.enums import (
    AssessmentItemType,
    DifficultyLevel,
    EducationLevel,
    SubjectArea,
)

__all__ = [
    "CBTAnswer",
    "CBTQuestion",
    "CBTQuestionResult",
    "CBTRequest",
    "CBTResponse",
    "CBTResult",
    "CBTSubmission",
]


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


class CBTRequest(BaseModel):
    """Curriculum scope and generation options for one computer-based test."""

    model_config = {"str_strip_whitespace": True}

    subject_area: SubjectArea
    topic_code: str | None = Field(default=None)
    grade_or_year: str | None = Field(default=None, description="e.g. 'P5', 'S1'.")
    education_level: EducationLevel | None = Field(default=None)
    curriculum_version_id: str | None = Field(default=None)
    num_questions: int = Field(default=10, ge=1, le=50)
    difficulty: DifficultyLevel | None = Field(default=None, description="None matches any difficulty.")
    question_types: list[AssessmentItemType] | None = Field(
        default=None, description="None matches any item type."
    )


class CBTQuestion(BaseModel):
    """One student-facing question — deliberately excludes ``correct_answer`` and ``explanation``."""

    model_config = {"frozen": True, "str_strip_whitespace": True}

    question_id: str = Field(..., min_length=1, description="Stable id: '{cko_id}:{item_code}'.")
    question: str
    item_type: AssessmentItemType
    difficulty: DifficultyLevel
    options: list[str] = Field(default_factory=list)
    marks: int = Field(..., ge=1)


class CBTResponse(BaseModel):
    """A generated computer-based test."""

    model_config = {"frozen": True}

    cbt_id: str = Field(default_factory=lambda: str(uuid4()))
    subject_area: SubjectArea
    topic_code: str | None = Field(default=None)
    questions: list[CBTQuestion] = Field(default_factory=list)
    total_marks: int = Field(default=0, ge=0)
    generated_at: datetime = Field(default_factory=_utcnow)
    metadata: dict[str, Any] = Field(default_factory=dict)


class CBTAnswer(BaseModel):
    """One submitted answer to one question."""

    model_config = {"str_strip_whitespace": True}

    question_id: str = Field(..., min_length=1)
    submitted_answer: str = Field(..., min_length=1)


class CBTSubmission(BaseModel):
    """A student's full set of answers to one generated test."""

    model_config = {"str_strip_whitespace": True}

    cbt_id: str = Field(..., min_length=1)
    answers: list[CBTAnswer] = Field(default_factory=list)


class CBTQuestionResult(BaseModel):
    """The marked outcome for one question."""

    model_config = {"frozen": True}

    question_id: str
    question: str
    submitted_answer: str | None
    correct_answer: str
    is_correct: bool
    marks_awarded: int = Field(..., ge=0)
    marks_possible: int = Field(..., ge=0)
    explanation: str


class CBTResult(BaseModel):
    """The fully marked outcome for one submission."""

    model_config = {"frozen": True}

    cbt_id: str
    total_marks_awarded: int = Field(..., ge=0)
    total_marks_possible: int = Field(..., ge=0)
    score_percentage: float = Field(..., ge=0.0, le=100.0)
    results: list[CBTQuestionResult] = Field(default_factory=list)
    marked_at: datetime = Field(default_factory=_utcnow)
    metadata: dict[str, Any] = Field(default_factory=dict)
