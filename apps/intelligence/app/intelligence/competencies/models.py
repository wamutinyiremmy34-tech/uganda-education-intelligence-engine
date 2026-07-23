"""Competency Engine data models."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.domain.competency import Competency
from app.intelligence.models.models import TopicReference
from app.knowledge.schemas.enums import SubjectArea


class CompetencyMapping(BaseModel):
    """Everything mapped to one competency: its definition, the topics that develop it, and the CKOs that carry it."""

    model_config = {"arbitrary_types_allowed": True}

    competency_code: str = Field(..., min_length=1)
    competency: Competency | None = Field(default=None, description="None if this competency code was never seen in the repository.")
    topic_references: list[TopicReference] = Field(default_factory=list)
    cko_ids: list[str] = Field(default_factory=list)


class AlignmentGap(BaseModel):
    """One topic within a subject that has no competency attached to it."""

    model_config = {"frozen": True, "str_strip_whitespace": True}

    subject_area: SubjectArea
    topic_code: str
    reason: str


class CurriculumAlignmentReport(BaseModel):
    """How completely one subject's topics are aligned to competencies."""

    model_config = {"frozen": True}

    subject_area: SubjectArea
    total_topics: int = Field(default=0, ge=0)
    topics_with_competencies: int = Field(default=0, ge=0)
    total_competencies_referenced: int = Field(default=0, ge=0)
    gaps: list[AlignmentGap] = Field(default_factory=list)

    @property
    def coverage_ratio(self) -> float:
        """Fraction (0.0-1.0) of topics that have at least one competency attached."""
        if self.total_topics == 0:
            return 0.0
        return self.topics_with_competencies / self.total_topics
