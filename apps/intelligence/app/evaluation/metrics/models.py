"""
MetricResult — the structured outcome of evaluating one MetricType.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from app.evaluation.metrics.enums import MetricType


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


class MetricResult(BaseModel):
    """
    The result of evaluating a single ``MetricType`` against one
    ``EvaluationInput``.

    Scored on a common 0-100 scale (matching ``Rubric`` / ``RubricScore``,
    see ``rubrics/models.py``) so results from different metrics can be
    combined without unit conversion.
    """

    model_config = {"frozen": True, "str_strip_whitespace": True}

    metric_type: MetricType = Field(..., description="Which evaluation dimension this result is for.")
    score: float = Field(..., ge=0.0, le=100.0, description="Score on a 0-100 scale.")
    max_score: float = Field(default=100.0, gt=0.0, description="Upper bound score represents; always 100 today.")
    passed: bool | None = Field(
        default=None,
        description="Optional pass/fail verdict against a threshold defined elsewhere (e.g. a Rubric).",
    )
    explanation: str | None = Field(
        default=None,
        max_length=2000,
        description="Human-readable rationale for the score.",
    )
    evidence: list[str] = Field(
        default_factory=list,
        description="Supporting excerpts/citations (e.g. CKO passages) backing the score.",
    )
    metric_version: str = Field(
        default="0.1.0",
        description="Version of the metric implementation that produced this result.",
    )
    computed_at: datetime = Field(default_factory=_utcnow)
    metadata: dict[str, Any] = Field(default_factory=dict)
