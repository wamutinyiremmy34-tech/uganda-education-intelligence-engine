"""SQLImportJobRepository — the production BaseImportJobRepository implementation, backed by the ``import_jobs`` table."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.knowledge.bulk_import.history.models import ImportJobRecord
from app.knowledge.bulk_import.history.orm import ImportJobORM
from app.knowledge.bulk_import.history.repository import BaseImportJobRepository


def _to_row(record: ImportJobRecord) -> ImportJobORM:
    return ImportJobORM(
        import_job_id=record.import_job_id,
        created_by=record.created_by,
        payload=record.model_dump_json(),
        created_at=record.created_at,
    )


def _from_row(row: ImportJobORM) -> ImportJobRecord:
    return ImportJobRecord.model_validate_json(row.payload)


class SQLImportJobRepository(BaseImportJobRepository):
    """``BaseImportJobRepository`` backed by the ``import_jobs`` table."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, record: ImportJobRecord) -> ImportJobRecord:
        self._session.add(_to_row(record))
        self._session.flush()
        return record

    def get_by_id(self, import_job_id: str) -> ImportJobRecord | None:
        row = self._session.get(ImportJobORM, import_job_id)
        return _from_row(row) if row is not None else None

    def list_all(self) -> list[ImportJobRecord]:
        rows = self._session.execute(select(ImportJobORM)).scalars().all()
        return [_from_row(row) for row in rows]
