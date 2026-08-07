"""BaseImportJobRepository — abstract contract for storing ``ImportJobRecord``s."""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.knowledge.bulk_import.history.models import ImportJobRecord


class BaseImportJobRepository(ABC):
    """Abstract repository for persisting and listing bulk-import run history."""

    @abstractmethod
    def create(self, record: ImportJobRecord) -> ImportJobRecord:
        """Persist a new import job record."""
        ...

    @abstractmethod
    def get_by_id(self, import_job_id: str) -> ImportJobRecord | None:
        """Return the record with the given id, or ``None`` if not found."""
        ...

    @abstractmethod
    def list_all(self) -> list[ImportJobRecord]:
        """Return every stored record, in no particular order — callers sort/paginate."""
        ...
