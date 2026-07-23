"""Human review data models."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, Field

from app.quality.scoring.models import QualityScore


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


class ReviewDecision(StrEnum):
    """A human reviewer's verdict on one job."""

    APPROVED = "approved"
    REJECTED = "rejected"
    CHANGES_REQUESTED = "changes_requested"


class ReviewRecord(BaseModel):
    """One human review event for one acquisition job."""

    model_config = {"frozen": True, "str_strip_whitespace": True}

    review_id: str = Field(default_factory=lambda: str(uuid4()))
    job_id: str = Field(..., min_length=1)
    reviewer_id: str | None = Field(default=None)
    decision: ReviewDecision
    notes: str | None = Field(default=None, max_length=2000)
    quality_score: QualityScore | None = Field(default=None)
    reviewed_at: datetime = Field(default_factory=_utcnow)
