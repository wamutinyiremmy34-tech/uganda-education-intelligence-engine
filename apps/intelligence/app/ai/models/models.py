"""
Core data models for the AI orchestration layer.

Three shapes, in the order they flow through a request's lifecycle:

    AIRequest              — what comes in
    OrchestrationContext   — what gets assembled about it (student,
                              curriculum scope, conversation, retrieved
                              CKOs — the last of which stays empty today,
                              see the package README)
    OrchestrationPlan       — what the orchestrator decides should happen
                              next: intent, required skill, whether
                              retrieval is needed, which prompt template
                              should later be used, which curriculum
                              version applies

Nothing here executes anything — no LLM call, no skill invocation, no
retrieval call. This is the planning layer only.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from app.ai.routing.enums import Intent
from app.knowledge.repository.models.models import SearchFilter
from app.knowledge.schemas.enums import EducationLevel, SubjectArea
from app.retrieval.models.models import RetrievedItem


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


class StudentContext(BaseModel):
    """Metadata about the learner making the request."""

    model_config = {"str_strip_whitespace": True}

    student_id: str | None = Field(default=None)
    grade_or_year: str | None = Field(default=None, description="e.g. 'P5', 'S1'.")
    education_level: EducationLevel | None = Field(default=None)
    preferred_language: str = Field(default="en", description="BCP-47 language code.")
    metadata: dict[str, Any] = Field(default_factory=dict)


class ConversationContext(BaseModel):
    """Metadata about the ongoing conversation/session, if any."""

    model_config = {"str_strip_whitespace": True}

    conversation_id: str | None = Field(default=None)
    turn_index: int = Field(default=0, ge=0)
    history_summary: str | None = Field(
        default=None,
        description="A placeholder for future conversation-history summarisation — not populated here.",
    )
    metadata: dict[str, Any] = Field(default_factory=dict)


class AIRequest(BaseModel):
    """
    The single inbound request the orchestrator plans for.

    Intent is deterministic from ``requested_intent`` (see
    ``app.ai.routing`` — there is no free-text intent classification
    anywhere in this package).
    """

    model_config = {"str_strip_whitespace": True}

    request_id: str = Field(default_factory=lambda: str(uuid4()))
    text: str = Field(..., min_length=1, description="The student's question or instruction text.")
    requested_intent: Intent | None = Field(
        default=None,
        description=(
            "Explicit intent when the caller already knows it (e.g. a 'Generate CBT' "
            "button was clicked). When unset, DeterministicIntentRouter falls back to "
            "its configured default."
        ),
    )
    subject_area: SubjectArea | None = Field(default=None)
    topic_code: str | None = Field(default=None)
    curriculum_version_id: str | None = Field(default=None)
    student: StudentContext = Field(default_factory=StudentContext)
    conversation: ConversationContext = Field(default_factory=ConversationContext)
    metadata: dict[str, Any] = Field(default_factory=dict)
    received_at: datetime = Field(default_factory=_utcnow)


class OrchestrationContext(BaseModel):
    """
    Everything assembled about a request before any prompt is built or any
    skill runs — ``ContextBuilder``'s output.

    ``retrieved_ckos`` exists as a field today but is never populated by
    anything in this package — no retrieval call happens here. It is a
    disclosed placeholder for the future milestone that wires the
    Retrieval Layer's output in before a skill executes (see the package
    README, "Future LLM integration").
    """

    model_config = {"arbitrary_types_allowed": True}

    request: AIRequest
    student: StudentContext
    conversation: ConversationContext
    curriculum_filter: SearchFilter | None = Field(
        default=None,
        description="Scoping filter derived from the request, for a future retrieval call.",
    )
    retrieved_ckos: list[RetrievedItem] = Field(
        default_factory=list,
        description="Populated by a future milestone's retrieval step. Always empty today.",
    )
    assembled_at: datetime = Field(default_factory=_utcnow)


class OrchestrationPlan(BaseModel):
    """
    The AIOrchestrator's decision for one request — nothing executed yet.
    """

    model_config = {"frozen": True, "arbitrary_types_allowed": True}

    request_id: str
    intent: Intent
    skill_name: str = Field(..., description="The registered skill identifier that should handle this intent.")
    requires_retrieval: bool
    prompt_template_id: str | None = Field(
        default=None, description="None if no template is registered yet for this intent."
    )
    curriculum_version_id: str | None = Field(default=None)
    context: OrchestrationContext
    decided_at: datetime = Field(default_factory=_utcnow)
