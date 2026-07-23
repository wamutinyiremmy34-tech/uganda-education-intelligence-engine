"""
Tutor Skill data models.

Three shapes, in the order they flow through one tutor request:

    TutorRequest   — what comes in (a student's question plus curriculum
                     hints — subject/topic/grade — the caller already
                     knows, if any)
    TutorContext   — assembled inside TutorService from the AI
                     Orchestrator's plan (curriculum_filter,
                     prompt_template_id) and the Retrieval Layer's actual
                     results (retrieved_ckos) — the input to prompt
                     building
    TutorResponse  — what goes out
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from app.knowledge.repository.models.models import SearchFilter
from app.knowledge.schemas.enums import EducationLevel, SubjectArea
from app.retrieval.models.models import RetrievedItem


class TutorRequest(BaseModel):
    """One student question, plus whatever curriculum scoping is already known."""

    model_config = {"str_strip_whitespace": True}

    text: str = Field(..., min_length=1, description="The student's question.")
    student_id: str | None = Field(default=None)
    conversation_id: str | None = Field(default=None)
    subject_area: SubjectArea | None = Field(default=None)
    topic_code: str | None = Field(default=None)
    grade_or_year: str | None = Field(default=None, description="e.g. 'P5', 'S1'.")
    education_level: EducationLevel | None = Field(default=None)
    curriculum_version_id: str | None = Field(default=None)


class TutorContext(BaseModel):
    """
    Everything assembled for one tutor request before prompt building.

    ``curriculum_filter`` and ``prompt_template_id`` come from
    ``AIOrchestrator.plan()``; ``retrieved_ckos`` comes from a real
    ``RetrievalService.retrieve()`` call TutorService makes when the plan
    says retrieval is required. Nothing here is invented locally.
    """

    model_config = {"arbitrary_types_allowed": True}

    request: TutorRequest
    curriculum_filter: SearchFilter | None = Field(default=None)
    retrieved_ckos: list[RetrievedItem] = Field(default_factory=list)
    prompt_template_id: str | None = Field(default=None)
    conversation_history: list[str] = Field(
        default_factory=list,
        description="Recent turns from the learner's LearningSession, if one was supplied — empty when none was.",
    )


class TutorResponse(BaseModel):
    """The Tutor Skill's structured output."""

    model_config = {"frozen": True}

    answer: str = Field(..., min_length=1)
    key_points: list[str] = Field(default_factory=list)
    examples: list[str] = Field(default_factory=list)
    practice_questions: list[str] = Field(default_factory=list)
    learning_outcomes: list[str] = Field(default_factory=list)
    confidence: float = Field(..., ge=0.0, le=1.0)
    metadata: dict[str, Any] = Field(default_factory=dict)
