"""Knowledge Analytics data models."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.intelligence.competencies.models import CurriculumAlignmentReport
from app.intelligence.models.mastery import MasteryBand
from app.knowledge.schemas.enums import CKOStatus, EducationLevel, SubjectArea


class RepositoryMetrics(BaseModel):
    """Aggregate counts across every CKO currently in the Knowledge Repository."""

    model_config = {"frozen": True}

    total_ckos: int = Field(default=0, ge=0)
    ckos_by_subject: dict[SubjectArea, int] = Field(default_factory=dict)
    ckos_by_status: dict[CKOStatus, int] = Field(default_factory=dict)
    ckos_by_education_level: dict[EducationLevel, int] = Field(default_factory=dict)


class CurriculumCoverageMetrics(BaseModel):
    """
    How completely one subject's already-authored content is aligned to
    competencies — see the package README's "Curriculum coverage" note
    for why this reuses the Competency Engine's alignment computation
    rather than an independent "master topic list" this codebase has no
    source of truth for.
    """

    model_config = {"frozen": True}

    subject_area: SubjectArea
    alignment: CurriculumAlignmentReport

    @property
    def coverage_ratio(self) -> float:
        return self.alignment.coverage_ratio


class StudentProgressMetrics(BaseModel):
    """Aggregate progress statistics across a set of StudentProfiles."""

    model_config = {"frozen": True}

    total_students: int = Field(default=0, ge=0)
    average_mastery_overall: float = Field(default=0.0, ge=0.0, le=100.0)
    weak_topic_count: int = Field(default=0, ge=0)
    mastery_band_distribution: dict[MasteryBand, int] = Field(default_factory=dict)
