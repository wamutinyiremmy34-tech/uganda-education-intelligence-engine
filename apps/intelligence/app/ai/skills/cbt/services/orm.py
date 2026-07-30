"""SQLAlchemy ORM model for the ``generated_cbts`` table (see ``sql_repository.py``)."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


class GeneratedCBTORM(Base):
    __tablename__ = "generated_cbts"

    cbt_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    payload: Mapped[str] = mapped_column(Text, nullable=False, doc="JSON-serialized GeneratedCBT — see sql_repository.py")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
