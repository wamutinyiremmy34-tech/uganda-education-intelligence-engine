"""
Request/response schemas for POST /evaluation.

Contract only — no route in this package runs any Evaluation Framework
metric or scorer (see app.evaluation, which itself has no concrete metric
implementation yet either).
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.knowledge.schemas.enums import SubjectArea


class EvaluationRequest(BaseModel):
    """A generated response to be evaluated against a rubric."""

    model_config = {"str_strip_whitespace": True}

    response_text: str = Field(..., min_length=1)
    rubric_code: str | None = Field(default=None)
    subject_area: SubjectArea | None = Field(default=None)
    source_cko_ids: list[str] = Field(default_factory=list)


class EvaluationResponseData(BaseModel):
    """What a completed evaluation will eventually return."""

    overall_score: float | None = Field(default=None, ge=0.0, le=100.0)
    passed: bool | None = Field(default=None)
    rubric_code: str | None = Field(default=None)
