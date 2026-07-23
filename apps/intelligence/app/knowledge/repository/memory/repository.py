"""
InMemoryKnowledgeRepository — a dict-backed KnowledgeRepository.

Useful for tests, request-scoped caches, and anywhere durability across
process restarts doesn't matter. Storage semantics (duplicate rejection,
validation, timestamping) are identical to ``FilesystemKnowledgeRepository``
— the two are interchangeable via the shared ``KnowledgeRepository``
interface.
"""

from __future__ import annotations

from collections.abc import Callable

from app.knowledge.repository.exceptions.exceptions import (
    CKONotFoundError,
    CKOValidationError,
    DuplicateCKOError,
)
from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.knowledge.repository.models.models import CKORecord, utcnow
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.validators.registry import CKOValidator

ValidateFn = Callable[[CanonicalKnowledgeObject], list[str]]


class InMemoryKnowledgeRepository(KnowledgeRepository):
    """
    In-memory ``KnowledgeRepository`` backed by a plain ``dict``.

    The validator is injected (defaulting to the real ``CKOValidator``) so
    tests can substitute a stub to exercise the duplicate/not-found paths
    without depending on the full validation rule set.
    """

    def __init__(self, validate_fn: ValidateFn = CKOValidator.validate) -> None:
        self._store: dict[str, CKORecord] = {}
        self._validate = validate_fn

    def save(self, cko: CanonicalKnowledgeObject) -> CKORecord:
        if cko.cko_id in self._store:
            raise DuplicateCKOError(cko.cko_id)

        errors = self._validate(cko)
        if errors:
            raise CKOValidationError(cko.cko_id, errors)

        now = utcnow()
        record = CKORecord(cko=cko, stored_at=now, updated_at=now, storage_version=1)
        self._store[cko.cko_id] = record
        return record

    def get_by_id(self, cko_id: str) -> CanonicalKnowledgeObject | None:
        record = self._store.get(cko_id)
        return record.cko if record is not None else None

    def update(self, cko: CanonicalKnowledgeObject) -> CKORecord:
        existing = self._store.get(cko.cko_id)
        if existing is None:
            raise CKONotFoundError(cko.cko_id)

        errors = self._validate(cko)
        if errors:
            raise CKOValidationError(cko.cko_id, errors)

        record = CKORecord(
            cko=cko,
            stored_at=existing.stored_at,
            updated_at=utcnow(),
            storage_version=existing.storage_version + 1,
        )
        self._store[cko.cko_id] = record
        return record

    def delete(self, cko_id: str) -> bool:
        return self._store.pop(cko_id, None) is not None

    def list(self) -> list[CanonicalKnowledgeObject]:
        return [record.cko for record in self._store.values()]

    def exists(self, cko_id: str) -> bool:
        return cko_id in self._store

    def count(self) -> int:
        return len(self._store)
