"""
Rubric models — the structural design that lets a set of MetricResults be
combined into a single 0-100 score for a generated response.

No scoring logic lives here (see ``app.evaluation.scorer`` for that
interface) — this module only defines the *shape* of a rubric and of a
completed rubric score.
"""

from __future__ import annotations

from datetime import UTC, datetime

from pydantic import BaseModel, Field, field_validator, model_validator

from app.evaluation.metrics.enums import MetricType

_WEIGHT_SUM_TOLERANCE = 1e-6


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


# ── Rubric definition ───────────────────────────────────────────────────────


class RubricCriterion(BaseModel):
    """
    One weighted criterion within a ``Rubric``, tied to a single
    ``MetricType``.
    """

    model_config = {"frozen": True, "str_strip_whitespace": True}

    code: str = Field(..., min_length=1, max_length=32, description="Unique code within the rubric, e.g. 'C1'.")
    description: str = Field(..., min_length=5, max_length=500, description="What this criterion assesses.")
    metric_type: MetricType = Field(..., description="Which MetricType this criterion is scored from.")
    weight: float = Field(..., ge=0.0, le=1.0, description="Fractional contribution to the overall score; all criteria must sum to 1.0.")
    max_score: float = Field(default=100.0, gt=0.0, description="Upper bound for this criterion's raw score.")


class Rubric(BaseModel):
    """
    A named, versioned set of weighted criteria used to combine
    ``MetricResult``s into a single 0-100 score for a generated response.
    """

    model_config = {"frozen": True, "str_strip_whitespace": True}

    code: str = Field(..., min_length=1, max_length=32, description="Unique rubric identifier, e.g. 'TUTOR-RESPONSE-V1'.")
    name: str = Field(..., min_length=2, max_length=200)
    description: str = Field(..., min_length=5, max_length=2000)
    version: str = Field(default="1.0.0", pattern=r"^\d+\.\d+\.\d+$")
    criteria: list[RubricCriterion] = Field(..., min_length=1)

    @field_validator("criteria", mode="after")
    @classmethod
    def _unique_criterion_codes(cls, v: list[RubricCriterion]) -> list[RubricCriterion]:
        codes = [c.code for c in v]
        if len(codes) != len(set(codes)):
            duplicates = {c for c in codes if codes.count(c) > 1}
            raise ValueError(f"Duplicate RubricCriterion codes within rubric: {duplicates}")
        return v

    @model_validator(mode="after")
    def _weights_sum_to_one(self) -> Rubric:
        total = sum(c.weight for c in self.criteria)
        if abs(total - 1.0) > _WEIGHT_SUM_TOLERANCE:
            raise ValueError(
                f"Rubric '{self.code}' criteria weights must sum to 1.0; got {total}."
            )
        return self

    def criterion_for(self, metric_type: MetricType) -> RubricCriterion | None:
        """Return the criterion scored from *metric_type*, if any."""
        return next((c for c in self.criteria if c.metric_type == metric_type), None)

    @property
    def metric_types(self) -> list[MetricType]:
        """All MetricTypes this rubric's criteria depend on, in order."""
        return [c.metric_type for c in self.criteria]


# ── Rubric scoring result ────────────────────────────────────────────────────


class CriterionScore(BaseModel):
    """The contribution of one ``RubricCriterion`` to a completed ``RubricScore``."""

    model_config = {"frozen": True}

    criterion_code: str = Field(..., min_length=1)
    metric_type: MetricType
    raw_score: float = Field(..., ge=0.0, le=100.0, description="The MetricResult.score this criterion was scored from.")
    weight: float = Field(..., ge=0.0, le=1.0)
    weighted_score: float = Field(..., ge=0.0, le=100.0, description="raw_score * weight — this criterion's contribution to the overall score.")


class RubricScore(BaseModel):
    """
    The result of scoring one ``EvaluationInput`` against one ``Rubric`` —
    the combined 0-100 score the task calls for.
    """

    model_config = {"frozen": True}

    rubric_code: str = Field(..., min_length=1)
    rubric_version: str = Field(default="1.0.0")
    overall_score: float = Field(..., ge=0.0, le=100.0)
    criterion_scores: list[CriterionScore] = Field(..., min_length=1)
    passed: bool | None = Field(default=None, description="Pass/fail verdict against a threshold defined by the caller.")
    scorer_version: str = Field(default="0.1.0")
    scored_at: datetime = Field(default_factory=_utcnow)
