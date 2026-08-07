"""InMemoryImportJobRepository — a dict-backed BaseImportJobRepository, for tests and defaults."""

from __future__ import annotations

from app.knowledge.bulk_import.history.models import ImportJobRecord
from app.knowledge.bulk_import.history.repository import BaseImportJobRepository


class InMemoryImportJobRepository(BaseImportJobRepository):
    """In-memory ``BaseImportJobRepository`` backed by a plain ``dict``."""

    def __init__(self) -> None:
        self._store: dict[str, ImportJobRecord] = {}

    def create(self, record: ImportJobRecord) -> ImportJobRecord:
        self._store[record.import_job_id] = record
        return record

    def get_by_id(self, import_job_id: str) -> ImportJobRecord | None:
        return self._store.get(import_job_id)

    def list_all(self) -> list[ImportJobRecord]:
        return list(self._store.values())
