"""
Core data models for Learning Session management.

Five shapes:

    SessionContext    — current curriculum metadata + current topic
                         tracking + active LearningObjectives for one
                         session
    ConversationTurn  — one turn of dialogue (student or tutor) within a
                         session
    ProgressSnapshot  — a point-in-time record of what a session has
                         covered so far — no mastery/score computation,
                         just a structural marker (see the package
                         README)
    LearningSession   — the aggregate root: identity, status, context,
                         and full conversation history

``LearningObjective`` is re-exported (not redefined) from
``app.domain.learning`` — see that package's README for why it's
platform-wide rather than session-specific.

No tutoring, CBT, or grading logic anywhere here — this is state, not
behaviour.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from app.domain.learning import LearningObjective
from app.knowledge.repository.models.models import SearchFilter
from app.knowledge.schemas.enums import EducationLevel, SubjectArea

__all__ = [
    "ConversationRole",
    "ConversationTurn",
    "LearningObjective",
    "LearningSession",
    "ProgressSnapshot",
    "SessionContext",
    "SessionStatus",
]


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


class SessionStatus(StrEnum):
    """Lifecycle state of a ``LearningSession``."""

    ACTIVE = "active"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class ConversationRole(StrEnum):
    """Who authored a ``ConversationTurn``."""

    STUDENT = "student"
    TUTOR = "tutor"
    SYSTEM = "system"


class SessionContext(BaseModel):
    """
    Current curriculum metadata and topic tracking for one session.

    ``curriculum_filter`` reuses ``SearchFilter`` (the same scoping shape
    used throughout Retrieval and the AI Orchestrator) so a session's
    "where is this learner right now" state is expressed identically to
    every other layer that scopes by curriculum placement.
    """

    model_config = {"str_strip_whitespace": True}

    subject_area: SubjectArea | None = Field(default=None)
    education_level: EducationLevel | None = Field(default=None)
    grade_or_year: str | None = Field(default=None, description="e.g. 'P5', 'S1'.")
    current_topic_code: str | None = Field(default=None, description="The topic this session is currently focused on.")
    curriculum_version_id: str | None = Field(default=None)
    objectives: list[LearningObjective] = Field(
        default_factory=list, description="Active LearningObjectives for this session."
    )

    @property
    def curriculum_filter(self) -> SearchFilter | None:
        """This context's curriculum scope, as a reusable ``SearchFilter`` — or ``None`` if unset."""
        filters = SearchFilter(
            subject_area=self.subject_area,
            education_level=self.education_level,
            grade_or_year=self.grade_or_year,
            topic_code=self.current_topic_code,
            curriculum_version_id=self.curriculum_version_id,
        )
        return None if filters.is_empty else filters


class ConversationTurn(BaseModel):
    """One turn of dialogue within a session."""

    model_config = {"frozen": True, "str_strip_whitespace": True}

    turn_index: int = Field(..., ge=0)
    role: ConversationRole
    text: str = Field(..., min_length=1)
    intent: str | None = Field(default=None, description="The Intent this turn was routed to, if any (stored as its string value).")
    created_at: datetime = Field(default_factory=_utcnow)


class ProgressSnapshot(BaseModel):
    """
    A point-in-time record of what a session has covered — no computed
    mastery/score. See the package README for why grading and mastery
    computation are explicitly out of scope here.
    """

    model_config = {"frozen": True}

    session_id: str = Field(..., min_length=1)
    topic_code: str | None = Field(default=None)
    objective_codes_covered: list[str] = Field(default_factory=list)
    turns_completed: int = Field(default=0, ge=0)
    captured_at: datetime = Field(default_factory=_utcnow)
    metadata: dict[str, Any] = Field(default_factory=dict)


class LearningSession(BaseModel):
    """The aggregate root: one learner's session, its status, context, and history."""

    model_config = {"str_strip_whitespace": True}

    session_id: str = Field(default_factory=lambda: str(uuid4()))
    student_id: str | None = Field(default=None)
    status: SessionStatus = Field(default=SessionStatus.ACTIVE)
    context: SessionContext = Field(default_factory=SessionContext)
    history: list[ConversationTurn] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)
    ended_at: datetime | None = Field(default=None)
