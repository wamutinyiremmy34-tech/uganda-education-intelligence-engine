"""
SQLAlchemy ORM model for the ``import_jobs`` table.

Same storage strategy as ``app.acquisition.jobs.orm.AcquisitionJobORM``: the
full ``ImportJobRecord`` (including its nested ``ImportReport``, which can
carry up to ``MAX_REPORTED_ITEMS`` per-item results) is stored as one JSON
blob (``payload``), with ``import_job_id``/``created_by``/``created_at``
duplicated as real, indexed columns for efficient listing/sorting.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


class ImportJobORM(Base):
    __tablename__ = "import_jobs"

    import_job_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    created_by: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    payload: Mapped[str] = mapped_column(Text, nullable=False, doc="Full ImportJobRecord.model_dump_json()")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, index=True)
