"""
FilesystemKnowledgeRepository — a JSON-file-backed KnowledgeRepository.

One file per CKO, named ``{cko_id}.json``, inside a configured directory.
Each file's contents are a full ``CKORecord`` dump (the CKO plus repository
bookkeeping — ``stored_at``, ``updated_at``, ``storage_version``), not a
bare CKO — that distinction matters for interoperating with
``KnowledgeRepositoryService.import_from_directory`` / ``export_to_directory``,
which read/write bare CKO JSON instead (see ``services/repository_service.py``
and the package README for why).
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from pydantic import ValidationError

from app.knowledge.repository.exceptions.exceptions import (
    CKONotFoundError,
    CKOValidationError,
    DuplicateCKOError,
    RepositoryIOError,
)
from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.knowledge.repository.models.models import CKORecord, utcnow
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.validators.registry import CKOValidator

ValidateFn = Callable[[CanonicalKnowledgeObject], list[str]]


class FilesystemKnowledgeRepository(KnowledgeRepository):
    """
    ``KnowledgeRepository`` backed by one JSON file per CKO on disk.

    The storage directory is created (including parents) if it does not
    already exist. The validator is injected the same way as
    ``InMemoryKnowledgeRepository``, for the same testability reasons.
    """

    def __init__(self, directory: Path | str, validate_fn: ValidateFn = CKOValidator.validate) -> None:
        self._directory = Path(directory)
        self._directory.mkdir(parents=True, exist_ok=True)
        self._validate = validate_fn

    def save(self, cko: CanonicalKnowledgeObject) -> CKORecord:
        if self.exists(cko.cko_id):
            raise DuplicateCKOError(cko.cko_id)

        errors = self._validate(cko)
        if errors:
            raise CKOValidationError(cko.cko_id, errors)

        now = utcnow()
        record = CKORecord(cko=cko, stored_at=now, updated_at=now, storage_version=1)
        self._write(record)
        return record

    def get_by_id(self, cko_id: str) -> CanonicalKnowledgeObject | None:
        path = self._path_for(cko_id)
        if not path.exists():
            return None
        return self._read(path).cko

    def update(self, cko: CanonicalKnowledgeObject) -> CKORecord:
        path = self._path_for(cko.cko_id)
        if not path.exists():
            raise CKONotFoundError(cko.cko_id)

        existing = self._read(path)

        errors = self._validate(cko)
        if errors:
            raise CKOValidationError(cko.cko_id, errors)

        record = CKORecord(
            cko=cko,
            stored_at=existing.stored_at,
            updated_at=utcnow(),
            storage_version=existing.storage_version + 1,
        )
        self._write(record)
        return record

    def delete(self, cko_id: str) -> bool:
        path = self._path_for(cko_id)
        if not path.exists():
            return False
        path.unlink()
        return True

    def list(self) -> list[CanonicalKnowledgeObject]:
        return [self._read(path).cko for path in sorted(self._directory.glob("*.json"))]

    def exists(self, cko_id: str) -> bool:
        return self._path_for(cko_id).exists()

    def count(self) -> int:
        return sum(1 for _ in self._directory.glob("*.json"))

    # ── Internals ────────────────────────────────────────────────────────────

    def _path_for(self, cko_id: str) -> Path:
        return self._directory / f"{cko_id}.json"

    def _write(self, record: CKORecord) -> None:
        path = self._path_for(record.cko.cko_id)
        try:
            path.write_text(record.model_dump_json(indent=2), encoding="utf-8")
        except OSError as exc:
            raise RepositoryIOError(
                f"Failed to write CKO '{record.cko.cko_id}' to '{path}': {exc}"
            ) from exc

    def _read(self, path: Path) -> CKORecord:
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise RepositoryIOError(f"Failed to read '{path}': {exc}") from exc

        try:
            return CKORecord.model_validate_json(raw)
        except ValidationError as exc:
            raise RepositoryIOError(
                f"'{path}' does not contain a valid stored CKO record: {exc}"
            ) from exc
