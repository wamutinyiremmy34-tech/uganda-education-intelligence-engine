"""
Core data models for the Knowledge Acquisition Platform.

    UploadedDocument  — a file registered for ingestion (identity, checksum, size)
    AcquisitionJob    — the aggregate root: one document's full journey
                        through the pipeline, its lifecycle state, and
                        everything produced along the way
    BatchJob          — a group of AcquisitionJobs ingested together
    BatchProgress     — a point-in-time progress summary for one BatchJob

``AcquisitionJob.generated_ckos`` holds full ``CanonicalKnowledgeObject``
instances (not just ids) so the Repository pipeline step has what it
needs at approval time without a second lookup — see
``app/acquisition/processing/``.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from app.acquisition.models.lifecycle import LifecycleState, LifecycleTransition
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.pipeline.models import DocumentFormat
from app.quality.scoring.models import QualityScore

__all__ = [
    "AcquisitionJob",
    "BatchJob",
    "BatchProgress",
    "UploadedDocument",
]


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


class UploadedDocument(BaseModel):
    """A file registered for ingestion."""

    model_config = {"frozen": True, "str_strip_whitespace": True}

    upload_id: str = Field(default_factory=lambda: str(uuid4()))
    original_filename: str = Field(..., min_length=1)
    stored_path: str = Field(..., min_length=1, description="Where this file can be read from on disk.")
    checksum: str = Field(..., min_length=1, description="SHA-256 hex digest of the file's contents.")
    size_bytes: int = Field(..., ge=0)
    uploaded_at: datetime = Field(default_factory=_utcnow)


class AcquisitionJob(BaseModel):
    """The aggregate root: one document's journey through the acquisition pipeline."""

    model_config = {"arbitrary_types_allowed": True}

    job_id: str = Field(default_factory=lambda: str(uuid4()))
    batch_id: str | None = Field(default=None)
    upload: UploadedDocument
    status: LifecycleState = Field(default=LifecycleState.UPLOADED)
    history: list[LifecycleTransition] = Field(default_factory=list)
    detected_format: DocumentFormat | None = Field(default=None, description="Set by the Classification stage.")
    generated_ckos: list[CanonicalKnowledgeObject] = Field(default_factory=list)
    quality_score: QualityScore | None = Field(default=None)
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)

    @property
    def is_failed(self) -> bool:
        """True if this job has recorded errors and did not reach GENERATED or beyond."""
        return bool(self.errors) and self.status in {
            LifecycleState.UPLOADED,
            LifecycleState.VALIDATED,
            LifecycleState.EXTRACTED,
            LifecycleState.CLEANED,
            LifecycleState.DETECTED,
        }


class BatchJob(BaseModel):
    """A group of ``AcquisitionJob``s ingested together (multiple files or a folder)."""

    model_config = {"frozen": False}

    batch_id: str = Field(default_factory=lambda: str(uuid4()))
    job_ids: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=_utcnow)


class BatchProgress(BaseModel):
    """A point-in-time progress summary for one ``BatchJob``."""

    model_config = {"frozen": True}

    batch_id: str
    total: int = Field(default=0, ge=0)
    completed: int = Field(default=0, ge=0, description="Jobs that reached PENDING_REVIEW or beyond.")
    failed: int = Field(default=0, ge=0, description="Jobs with recorded errors that never reached GENERATED.")
    in_progress: int = Field(default=0, ge=0)
    percent_complete: float = Field(default=0.0, ge=0.0, le=100.0)
    metadata: dict[str, Any] = Field(default_factory=dict)
