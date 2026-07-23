"""
CKO Builder Factory.

Provides ``CKOBuilder`` — a fluent, step-by-step constructor for
``CanonicalKnowledgeObject`` instances — and ``CKORepository`` — a thin
in-memory store that loads CKOs from JSON fixture files.

Design rationale
----------------
- The builder enforces a clear construction sequence without requiring
  callers to know the full CKO schema up-front.
- The repository isolates I/O from the domain model so the rest of the
  application always works with validated ``CanonicalKnowledgeObject``
  instances rather than raw dicts.
- Both classes depend only on the schemas and validators packages; they
  have no knowledge of the HTTP layer, the LLM engine, or the database.

Usage — builder::

    cko = (
        CKOBuilder()
        .with_metadata(version="1.0.0", created_by="ncdc")
        .with_curriculum(curriculum)
        .with_subject(subject)
        .with_topic(topic)
        .with_competencies([competency])
        .with_knowledge_content([content_block])
        .with_assessment_items([item])
        .with_difficulty(DifficultyLevel.APPLY)
        .build()
    )

Usage — repository::

    repo = CKORepository.from_directory(Path("app/knowledge/objects/samples"))
    cko  = repo.get("some-uuid")
    all_ = repo.list_all()
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.schemas.content import AssessmentItem, KnowledgeContent
from app.knowledge.schemas.curriculum import Competency, Curriculum, Subject, Topic
from app.knowledge.schemas.enums import CKOStatus, DifficultyLevel
from app.knowledge.schemas.metadata import CKOMetadata
from app.knowledge.validators.registry import CKOValidator


class CKOBuilder:
    """
    Fluent builder for ``CanonicalKnowledgeObject``.

    Every ``with_*`` method returns ``self`` so calls can be chained.
    ``build()`` runs the full validator registry before returning the object,
    guaranteeing that only valid CKOs leave the factory.
    """

    def __init__(self) -> None:
        self._metadata: CKOMetadata = CKOMetadata()
        self._status: CKOStatus = CKOStatus.DRAFT
        self._curriculum: Curriculum | None = None
        self._subject: Subject | None = None
        self._topic: Topic | None = None
        self._competencies: list[Competency] = []
        self._knowledge_content: list[KnowledgeContent] = []
        self._assessment_items: list[AssessmentItem] = []
        self._difficulty: DifficultyLevel = DifficultyLevel.UNDERSTAND
        self._related_cko_ids: list[str] = []

    # ── Fluent setters ─────────────────────────────────────────────────────────

    def with_metadata(self, **kwargs: Any) -> CKOBuilder:
        """
        Override individual metadata fields.

        Accepts any field names that ``CKOMetadata`` declares.
        Example::

            builder.with_metadata(version="2.0.0", created_by="ncdc-team")
        """
        current = self._metadata.model_dump()
        current.update(kwargs)
        self._metadata = CKOMetadata(**current)
        return self

    def with_status(self, status: CKOStatus) -> CKOBuilder:
        self._status = status
        return self

    def with_curriculum(self, curriculum: Curriculum) -> CKOBuilder:
        self._curriculum = curriculum
        return self

    def with_subject(self, subject: Subject) -> CKOBuilder:
        self._subject = subject
        return self

    def with_topic(self, topic: Topic) -> CKOBuilder:
        self._topic = topic
        return self

    def with_competencies(self, competencies: list[Competency]) -> CKOBuilder:
        self._competencies = list(competencies)
        return self

    def with_knowledge_content(
        self, content: list[KnowledgeContent]
    ) -> CKOBuilder:
        self._knowledge_content = list(content)
        return self

    def with_assessment_items(
        self, items: list[AssessmentItem]
    ) -> CKOBuilder:
        self._assessment_items = list(items)
        return self

    def with_difficulty(self, difficulty: DifficultyLevel) -> CKOBuilder:
        self._difficulty = difficulty
        return self

    def with_related_cko_ids(self, ids: list[str]) -> CKOBuilder:
        self._related_cko_ids = list(ids)
        return self

    # ── Build ──────────────────────────────────────────────────────────────────

    def build(self, skip_validation: bool = False) -> CanonicalKnowledgeObject:
        """
        Construct and return a validated ``CanonicalKnowledgeObject``.

        Args:
            skip_validation: Set to ``True`` only in tests that deliberately
                             create invalid objects to assert on error handling.

        Raises:
            RuntimeError:  If curriculum, subject, or topic have not been set.
            ValueError:    If ``CKOValidator`` finds any rule violations
                           (unless ``skip_validation=True``).
        """
        missing = [
            name
            for name, value in [
                ("curriculum", self._curriculum),
                ("subject", self._subject),
                ("topic", self._topic),
            ]
            if value is None
        ]
        if missing:
            raise RuntimeError(
                f"Cannot build CKO — required fields not set: {missing}. "
                "Call the corresponding with_*() methods first."
            )

        cko = CanonicalKnowledgeObject(
            metadata=self._metadata,
            status=self._status,
            curriculum=self._curriculum,       # type: ignore[arg-type]
            subject=self._subject,             # type: ignore[arg-type]
            topic=self._topic,                 # type: ignore[arg-type]
            competencies=self._competencies,
            knowledge_content=self._knowledge_content,
            assessment_items=self._assessment_items,
            overall_difficulty=self._difficulty,
            related_cko_ids=self._related_cko_ids,
        )

        if not skip_validation:
            CKOValidator.validate_or_raise(cko)

        return cko


# ── Repository ─────────────────────────────────────────────────────────────────


class CKORepository:
    """
    In-memory store of ``CanonicalKnowledgeObject`` instances.

    Loaded from JSON files on disk; keyed by ``metadata.id``.
    Intended for use by the RAG pipeline, the tutor engine, and the
    assessment generator to retrieve validated knowledge objects at runtime.
    """

    def __init__(self) -> None:
        self._store: dict[str, CanonicalKnowledgeObject] = {}

    # ── Class-level factory methods ────────────────────────────────────────────

    @classmethod
    def from_directory(cls, directory: Path) -> CKORepository:
        """
        Load all ``*.json`` files from *directory* as CKOs.

        Files that fail to parse or fail validation are skipped with a
        warning printed to stderr — the repository is still returned with
        all successfully loaded objects so a single bad fixture does not
        block startup.
        """
        import sys

        repo = cls()
        if not directory.exists():
            print(
                f"CKORepository: directory '{directory}' does not exist — "
                "starting with empty repository.",
                file=sys.stderr,
            )
            return repo

        for json_path in sorted(directory.glob("*.json")):
            try:
                cko = cls._load_file(json_path)
                repo._store[cko.metadata.id] = cko
            except Exception as exc:
                print(
                    f"CKORepository: skipping '{json_path.name}' — {exc}",
                    file=sys.stderr,
                )

        return repo

    @classmethod
    def from_file(cls, path: Path) -> CKORepository:
        """Load a single JSON file as a one-entry repository."""
        repo = cls()
        cko = cls._load_file(path)
        repo._store[cko.metadata.id] = cko
        return repo

    @staticmethod
    def _load_file(path: Path) -> CanonicalKnowledgeObject:
        raw = json.loads(path.read_text(encoding="utf-8"))
        cko = CanonicalKnowledgeObject.model_validate(raw)
        CKOValidator.validate_or_raise(cko)
        return cko

    # ── Query methods ──────────────────────────────────────────────────────────

    def get(self, cko_id: str) -> CanonicalKnowledgeObject | None:
        """Return the CKO with the given ID, or ``None`` if not found."""
        return self._store.get(cko_id)

    def get_or_raise(self, cko_id: str) -> CanonicalKnowledgeObject:
        """Return the CKO with the given ID, raising ``KeyError`` if missing."""
        cko = self._store.get(cko_id)
        if cko is None:
            raise KeyError(f"CKO '{cko_id}' not found in repository.")
        return cko

    def list_all(self) -> list[CanonicalKnowledgeObject]:
        """Return all loaded CKOs in insertion order."""
        return list(self._store.values())

    def filter_by_subject_area(
        self, subject_area: str
    ) -> list[CanonicalKnowledgeObject]:
        """Return CKOs whose subject.subject_area matches *subject_area*."""
        return [
            cko
            for cko in self._store.values()
            if cko.subject.subject_area == subject_area
        ]

    def filter_by_education_level(
        self, level: str
    ) -> list[CanonicalKnowledgeObject]:
        """Return CKOs whose education level matches *level*."""
        return [
            cko
            for cko in self._store.values()
            if cko.subject.education_level.level == level
        ]

    def __len__(self) -> int:
        return len(self._store)

    def __contains__(self, cko_id: str) -> bool:
        return cko_id in self._store
