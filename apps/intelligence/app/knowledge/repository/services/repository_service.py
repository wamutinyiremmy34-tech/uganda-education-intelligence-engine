"""
KnowledgeRepositoryService — bulk import/export for any KnowledgeRepository.

Import and export work against plain, bare CKO JSON files (the same format
as ``app/knowledge/objects/samples/*.json``) rather than the
``FilesystemKnowledgeRepository``'s own on-disk ``CKORecord`` format. This
means:

  - You can import the existing knowledge-layer sample fixtures directly.
  - Exporting from any repository produces files that ``CKORepository``
    (the existing, simpler loader in ``app.knowledge.objects.factory``) and
    ``CKORepository.from_directory`` can also read.
  - Import/export is entirely independent of which storage backend the
    injected repository uses — the same service works unchanged against
    ``InMemoryKnowledgeRepository`` or ``FilesystemKnowledgeRepository``.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import ValidationError

from app.knowledge.repository.exceptions.exceptions import (
    CKOValidationError,
    DuplicateCKOError,
)
from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.knowledge.schemas.cko import CanonicalKnowledgeObject


@dataclass(frozen=True)
class SkippedImport:
    """One file that could not be imported, and why."""

    source_path: str
    reason: str


@dataclass(frozen=True)
class ImportResult:
    """
    Outcome of an ``import_from_directory`` call.

    A single malformed or duplicate file never aborts the whole import — it
    is recorded in ``skipped`` and the rest of the directory still gets
    processed, mirroring ``CKORepository.from_directory``'s skip-and-continue
    behaviour.
    """

    imported_ids: list[str] = field(default_factory=list)
    skipped: list[SkippedImport] = field(default_factory=list)

    @property
    def imported_count(self) -> int:
        return len(self.imported_ids)

    @property
    def skipped_count(self) -> int:
        return len(self.skipped)

    @property
    def is_fully_successful(self) -> bool:
        return not self.skipped


class KnowledgeRepositoryService:
    """
    Higher-level facade over an injected ``KnowledgeRepository`` for bulk
    import/export.

    Has no storage backend of its own — every operation delegates to
    whichever ``KnowledgeRepository`` was injected, so the same service
    works identically for in-memory and filesystem repositories.
    """

    def __init__(self, repository: KnowledgeRepository) -> None:
        self._repository = repository

    def import_from_directory(self, directory: Path | str) -> ImportResult:
        """
        Import every ``*.json`` file in *directory* as a CKO via
        ``repository.save()``.

        Never raises: files that fail to parse, fail CKO validation, or
        collide with an already-stored id are recorded in
        ``ImportResult.skipped`` rather than aborting the whole import.
        """
        directory = Path(directory)
        imported: list[str] = []
        skipped: list[SkippedImport] = []

        if not directory.exists():
            return ImportResult(
                imported_ids=[],
                skipped=[
                    SkippedImport(
                        source_path=str(directory), reason="Directory does not exist."
                    )
                ],
            )

        for json_path in sorted(directory.glob("*.json")):
            try:
                raw = json.loads(json_path.read_text(encoding="utf-8"))
                cko = CanonicalKnowledgeObject.model_validate(raw)
                self._repository.save(cko)
                imported.append(cko.cko_id)
            except (
                json.JSONDecodeError,
                ValidationError,
                DuplicateCKOError,
                CKOValidationError,
                OSError,
            ) as exc:
                skipped.append(SkippedImport(source_path=str(json_path), reason=str(exc)))

        return ImportResult(imported_ids=imported, skipped=skipped)

    def export_to_directory(self, directory: Path | str) -> int:
        """
        Write every CKO currently in the repository to *directory* as
        ``{cko_id}.json`` (bare CKO dumps, not ``CKORecord`` wrappers).

        Returns the number of files written. Creates *directory* (including
        parents) if it does not already exist.
        """
        target = Path(directory)
        target.mkdir(parents=True, exist_ok=True)

        ckos = self._repository.list()
        for cko in ckos:
            path = target / f"{cko.cko_id}.json"
            path.write_text(cko.model_dump_json(indent=2), encoding="utf-8")

        return len(ckos)
