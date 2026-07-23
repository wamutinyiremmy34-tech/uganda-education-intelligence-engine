"""QualitySummaryReport — aggregate quality statistics across many scored jobs."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.quality.scoring.models import QualityScore


class QualitySummaryReport(BaseModel):
    """Aggregate pass/fail counts and average scores across a set of ``QualityScore``s."""

    model_config = {"frozen": True}

    total: int = Field(default=0, ge=0)
    passed: int = Field(default=0, ge=0)
    failed: int = Field(default=0, ge=0)
    average_overall_score: float = Field(default=0.0, ge=0.0, le=100.0)
    average_extraction_score: float = Field(default=0.0, ge=0.0, le=100.0)
    average_classification_score: float = Field(default=0.0, ge=0.0, le=100.0)
    average_metadata_score: float = Field(default=0.0, ge=0.0, le=100.0)


class QualityReportBuilder:
    """Builds a ``QualitySummaryReport`` from a list of ``QualityScore``s."""

    def build(self, scores: list[QualityScore]) -> QualitySummaryReport:
        if not scores:
            return QualitySummaryReport()

        total = len(scores)
        passed = sum(1 for s in scores if s.passed)
        return QualitySummaryReport(
            total=total,
            passed=passed,
            failed=total - passed,
            average_overall_score=sum(s.overall_score for s in scores) / total,
            average_extraction_score=sum(s.extraction_score for s in scores) / total,
            average_classification_score=sum(s.classification_score for s in scores) / total,
            average_metadata_score=sum(s.metadata_score for s in scores) / total,
        )
