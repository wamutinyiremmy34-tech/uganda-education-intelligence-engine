"""
Evaluation report models — aggregate one or more scored EvaluationInputs
into a single reportable artefact.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from app.evaluation.metrics.models import MetricResult
from app.evaluation.rubrics.models import RubricScore


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


class EvaluationReportStatus(StrEnum):
    """Lifecycle state of an evaluation report."""

    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


class EvaluationRecord(BaseModel):
    """
    One evaluated response: its individual metric results and (if scored
    against a rubric) its combined ``RubricScore``.
    """

    model_config = {"frozen": True}

    record_id: str = Field(default_factory=lambda: str(uuid4()))
    input_summary: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Short description of what was evaluated — not the full response text.",
    )
    capability: str | None = Field(default=None)
    metric_results: list[MetricResult] = Field(default_factory=list)
    rubric_score: RubricScore | None = Field(default=None)
    evaluated_at: datetime = Field(default_factory=_utcnow)
    metadata: dict[str, Any] = Field(default_factory=dict)


class EvaluationReport(BaseModel):
    """
    A named, generated collection of ``EvaluationRecord``s — the top-level
    artefact produced by a benchmark run or an ad-hoc evaluation batch.
    """

    model_config = {"frozen": False, "str_strip_whitespace": True}

    report_id: str = Field(default_factory=lambda: str(uuid4()))
    title: str = Field(..., min_length=1, max_length=200)
    rubric_code: str | None = Field(
        default=None,
        description="The Rubric.code every record's rubric_score (if any) should share.",
    )
    status: EvaluationReportStatus = Field(default=EvaluationReportStatus.PENDING)
    generated_at: datetime = Field(default_factory=_utcnow)
    records: list[EvaluationRecord] = Field(default_factory=list)
    notes: str | None = Field(default=None, max_length=2000)

    @property
    def record_count(self) -> int:
        return len(self.records)

    @property
    def scored_records(self) -> list[EvaluationRecord]:
        """Records that have a rubric_score attached."""
        return [r for r in self.records if r.rubric_score is not None]

    @property
    def average_score(self) -> float | None:
        """Mean overall_score across scored records, or None if none are scored."""
        scored = self.scored_records
        if not scored:
            return None
        return sum(r.rubric_score.overall_score for r in scored if r.rubric_score) / len(scored)

    @property
    def pass_rate(self) -> float | None:
        """Fraction of scored records with rubric_score.passed is True, or None if none set a verdict."""
        verdicts = [r.rubric_score.passed for r in self.scored_records if r.rubric_score and r.rubric_score.passed is not None]
        if not verdicts:
            return None
        return sum(1 for v in verdicts if v) / len(verdicts)
