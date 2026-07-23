"""
CurriculumVersionRegistry — in-memory store and resolver for
CurriculumVersion records.

Mirrors the design of ``app.knowledge.objects.factory.CKORepository``: loads
validated records from JSON files and exposes query helpers rather than raw
dicts to the rest of the application. Deliberately has no knowledge of the
HTTP layer, the LLM engine, or a real database — the same isolation
principle CKORepository already follows.

Backward-compatibility resolution
----------------------------------
``resolve()``/``get()`` find a version by id regardless of its status
(ACTIVE, SUPERSEDED, or ARCHIVED) — a CKO authored against a
since-superseded version must still resolve correctly, it does not become
"not found" just because a newer version now exists.
``resolve_effective()`` finds whichever version of a given curriculum was in
force on a given date, which is how older, un-versioned CKOs can still be
related back to "the version that would have applied at the time" if that
information is ever backfilled.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

from app.knowledge.schemas.versioning import CurriculumAuthority, CurriculumVersion


class CurriculumVersionRegistry:
    """
    In-memory store of ``CurriculumVersion`` records, keyed by ``version_id``.
    """

    def __init__(self) -> None:
        self._store: dict[str, CurriculumVersion] = {}

    # ── Class-level factory methods ────────────────────────────────────────────

    @classmethod
    def from_directory(cls, directory: Path) -> CurriculumVersionRegistry:
        """
        Load all ``*.json`` files from *directory* as ``CurriculumVersion``
        records.

        Files that fail to parse or fail validation are skipped with a
        warning printed to stderr — a single bad fixture does not block
        startup, matching ``CKORepository.from_directory``'s behaviour.
        """
        registry = cls()
        if not directory.exists():
            print(
                f"CurriculumVersionRegistry: directory '{directory}' does not "
                "exist — starting with an empty registry.",
                file=sys.stderr,
            )
            return registry

        for json_path in sorted(directory.glob("*.json")):
            try:
                registry.add(cls._load_file(json_path))
            except Exception as exc:  # noqa: BLE001
                print(
                    f"CurriculumVersionRegistry: skipping '{json_path.name}' — {exc}",
                    file=sys.stderr,
                )

        return registry

    @staticmethod
    def _load_file(path: Path) -> CurriculumVersion:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return CurriculumVersion.model_validate(raw)

    # ── Mutation ────────────────────────────────────────────────────────────────

    def add(self, version: CurriculumVersion) -> None:
        """
        Register *version*.

        Raises:
            ValueError: If a version with the same ``version_id`` is already
                registered — version records are immutable once added.
        """
        if version.version_id in self._store:
            raise ValueError(
                f"CurriculumVersion '{version.version_id}' is already registered."
            )
        self._store[version.version_id] = version

    # ── Query ──────────────────────────────────────────────────────────────────

    def get(self, version_id: str) -> CurriculumVersion | None:
        """Return the version with the given id, or ``None`` if not found."""
        return self._store.get(version_id)

    def get_or_raise(self, version_id: str) -> CurriculumVersion:
        """Return the version with the given id, raising ``KeyError`` if missing."""
        version = self._store.get(version_id)
        if version is None:
            raise KeyError(f"CurriculumVersion '{version_id}' not found in registry.")
        return version

    def list_all(self) -> list[CurriculumVersion]:
        """Return all registered versions, across every curriculum and status."""
        return list(self._store.values())

    def list_for_curriculum(self, curriculum_code: str) -> list[CurriculumVersion]:
        """Return every version registered for a given ``Curriculum.code``."""
        return [v for v in self._store.values() if v.curriculum_code == curriculum_code]

    def history_of(self, version_id: str) -> list[CurriculumVersion]:
        """
        Walk backward through ``supersedes_version_id`` starting at
        *version_id*, returning the full chain from newest to oldest.

        Used to explain how a CKO's referenced version relates to earlier
        releases, even after that version has been superseded or archived.
        Stops gracefully (rather than looping) if the chain is malformed.
        """
        chain: list[CurriculumVersion] = []
        seen: set[str] = set()
        current = self.get(version_id)

        while current is not None and current.version_id not in seen:
            chain.append(current)
            seen.add(current.version_id)
            current = (
                self.get(current.supersedes_version_id)
                if current.supersedes_version_id
                else None
            )

        return chain

    def resolve_effective(
        self,
        curriculum_code: str,
        as_of: date | None = None,
        *,
        authority: CurriculumAuthority | None = None,
    ) -> CurriculumVersion | None:
        """
        Return whichever version of *curriculum_code* was effective on
        *as_of* (defaults to today).

        A single ``curriculum_code`` can legitimately have versions from more
        than one authority — e.g. an NCDC syllabus revision and a UNEB
        assessment-standard update both issued "for" the same underlying
        curriculum. Pass *authority* to disambiguate; omitting it searches
        across all authorities, which only makes sense when the caller
        already knows only one authority publishes versions for that code.

        Returns ``None`` when nothing matches — callers should treat that as
        "no versioning information available" rather than an error, so that
        older or un-versioned CKOs remain usable without it.
        """
        target_date = as_of if as_of is not None else date.today()
        candidates = [
            version
            for version in self.list_for_curriculum(curriculum_code)
            if version.is_effective_on(target_date)
            and (authority is None or version.authority == authority)
        ]
        if not candidates:
            return None
        # Under normal, non-overlapping data there is at most one match per
        # authority; prefer the most recently started version defensively.
        return max(candidates, key=lambda version: version.effective_from)

    def __len__(self) -> int:
        return len(self._store)

    def __contains__(self, version_id: str) -> bool:
        return version_id in self._store
