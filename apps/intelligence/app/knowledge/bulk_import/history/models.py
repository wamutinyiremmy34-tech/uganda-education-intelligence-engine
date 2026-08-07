"""
ImportJobRecord — one persisted run of the Bulk JSON Import Engine.

Distinct from ``bulk_import.models.ImportReport`` (that run's *outcome*,
already returned to the caller of ``POST /knowledge/import-json``):
``ImportJobRecord`` wraps a report with the bookkeeping needed to list and
look up runs later — an id, who ran it, when, and what the source label
was (e.g. "3 files" or a single filename) — none of which the import
engine itself needs to know about to do its job.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from pydantic import BaseModel, Field

from app.knowledge.bulk_import.models import ImportReport


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


class ImportJobRecord(BaseModel):
    """One persisted bulk-import run, plus its full ``ImportReport``."""

    model_config = {"frozen": True}

    import_job_id: str = Field(default_factory=lambda: str(uuid4()))
    source_label: str = Field(..., min_length=1, description="e.g. a single filename, or '12 files'.")
    created_by: str = Field(..., min_length=1, description="Email of the super administrator who ran this import.")
    created_at: datetime = Field(default_factory=_utcnow)
    report: ImportReport
