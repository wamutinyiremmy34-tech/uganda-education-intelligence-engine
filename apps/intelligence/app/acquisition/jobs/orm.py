"""
SQLAlchemy ORM model for the ``acquisition_jobs`` table.

Mirrors the storage strategy ``app.knowledge.repository.filesystem.
repository.FilesystemKnowledgeRepository`` already uses for
``CanonicalKnowledgeObject`` — the full ``AcquisitionJob`` (a rich,
nested Pydantic aggregate: history, generated CKOs, quality score, ...)
is stored as one JSON blob (``payload``) rather than exploded across
relational columns, so this table never needs a migration when
``AcquisitionJob``'s internal shape changes. ``job_id``/``batch_id``/
``status`` are duplicated as real, indexed columns because
``BaseJobRepository``'s own interface (``list_by_batch``,
``list_by_status``) needs to filter by them efficiently — see
``app.acquisition.jobs.sql.SQLJobRepository``.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import DateTime, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


class AcquisitionJobORM(Base):
    __tablename__ = "acquisition_jobs"
    __table_args__ = (Index("ix_acquisition_jobs_batch_status", "batch_id", "status"),)

    job_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    batch_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    payload: Mapped[str] = mapped_column(Text, nullable=False, doc="Full AcquisitionJob.model_dump_json()")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )
