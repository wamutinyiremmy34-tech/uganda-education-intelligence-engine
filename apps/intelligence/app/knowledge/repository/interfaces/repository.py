"""
KnowledgeRepository — the abstract contract every CKO storage backend must
implement.

Concrete backends (``InMemoryKnowledgeRepository``,
``FilesystemKnowledgeRepository``) implement only the storage primitives —
``save``, ``get_by_id``, ``update``, ``delete``, ``list``, ``exists``,
``count``. Everything search-related (``search`` and every ``find_by_*``
convenience method) is provided here as a concrete Template Method built on
top of ``list()``, so every backend gets identical, correct filtering
semantics for free and can never drift out of sync with one another.

No embeddings, no vector search, no LLM calls — every match in this package
is a deterministic equality check (see ``models.SearchFilter``).
"""

from __future__ import annotations

import builtins
from abc import ABC, abstractmethod

from app.knowledge.repository.models.models import CKORecord, SearchFilter, filter_ckos
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.schemas.enums import SubjectArea


class KnowledgeRepository(ABC):
    """
    Abstract repository for storing and retrieving Canonical Knowledge
    Objects.

    Every ``save()``/``update()`` implementation MUST:
      - Validate the CKO (via an injected validator, see concrete backends).
      - Reject duplicates on ``save()`` (raise ``DuplicateCKOError``).
      - Reject unknown ids on ``update()`` (raise ``CKONotFoundError``).
      - Generate/refresh repository-level timestamps on the returned
        ``CKORecord``.
    """

    # ── Core storage primitives (backend-specific) ──────────────────────────

    @abstractmethod
    def save(self, cko: CanonicalKnowledgeObject) -> CKORecord:
        """
        Persist a new CKO.

        Raises:
            DuplicateCKOError: If a CKO with the same ``cko_id`` already exists.
            CKOValidationError: If the CKO fails ``CKOValidator``'s rules.
        """
        ...

    @abstractmethod
    def get_by_id(self, cko_id: str) -> CanonicalKnowledgeObject | None:
        """Return the CKO with the given id, or ``None`` if not found."""
        ...

    @abstractmethod
    def update(self, cko: CanonicalKnowledgeObject) -> CKORecord:
        """
        Overwrite an existing CKO with a new revision of itself.

        Raises:
            CKONotFoundError: If no CKO with this ``cko_id`` is stored yet —
                use ``save()`` to create one.
            CKOValidationError: If the CKO fails ``CKOValidator``'s rules.
        """
        ...

    @abstractmethod
    def delete(self, cko_id: str) -> bool:
        """Delete the CKO with the given id. Returns True if it existed."""
        ...

    @abstractmethod
    def list(self) -> list[CanonicalKnowledgeObject]:
        """Return every stored CKO."""
        ...

    @abstractmethod
    def exists(self, cko_id: str) -> bool:
        """True if a CKO with this id is stored."""
        ...

    @abstractmethod
    def count(self) -> int:
        """Number of stored CKOs."""
        ...

    # ── Search (concrete — Template Method built on list()) ─────────────────
    #
    # Return types below use `builtins.list[...]` rather than the bare
    # `list[...]` generic: this class defines its own method named `list`
    # (per the task's required interface), which shadows the builtin `list`
    # name for annotation resolution in every method defined after it in
    # this class body. Qualifying via `builtins.list` sidesteps that
    # ambiguity unambiguously rather than renaming the required method.

    def search(self, filters: SearchFilter) -> builtins.list[CanonicalKnowledgeObject]:
        """
        Return every stored CKO matching *filters*.

        The general-purpose search entry point — every ``find_by_*``
        convenience method below is defined in terms of this one.
        """
        return filter_ckos(self.list(), filters)

    def find_by_subject(
        self, subject_area: SubjectArea
    ) -> builtins.list[CanonicalKnowledgeObject]:
        """Return every CKO whose ``subject.subject_area`` matches."""
        return self.search(SearchFilter(subject_area=subject_area))

    def find_by_class(self, grade_or_year: str) -> builtins.list[CanonicalKnowledgeObject]:
        """Return every CKO whose ``subject.education_level.grade_or_year`` matches (e.g. 'P5')."""
        return self.search(SearchFilter(grade_or_year=grade_or_year))

    def find_by_topic(self, topic_code: str) -> builtins.list[CanonicalKnowledgeObject]:
        """Return every CKO whose ``topic.code`` matches."""
        return self.search(SearchFilter(topic_code=topic_code))

    def find_by_curriculum_version(
        self, curriculum_version_id: str
    ) -> builtins.list[CanonicalKnowledgeObject]:
        """Return every CKO whose ``metadata.curriculum_version_id`` matches."""
        return self.search(SearchFilter(curriculum_version_id=curriculum_version_id))
