"""Learning Path Engine data models."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.intelligence.models.models import TopicReference
from app.knowledge.schemas.enums import SubjectArea


class LearningSequence(BaseModel):
    """A dependency-respecting order to study one subject's topics in."""

    model_config = {"frozen": True}

    subject_area: SubjectArea
    topic_codes: list[str] = Field(default_factory=list)


class NextTopicSuggestion(BaseModel):
    """One topic a learner could study next, because its prerequisites are already satisfied."""

    model_config = {"frozen": True}

    topic_reference: TopicReference
    reason: str
