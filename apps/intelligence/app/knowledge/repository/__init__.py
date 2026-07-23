"""
knowledge.repository — the Knowledge Repository: storage and retrieval of
Canonical Knowledge Objects.

No embeddings, no vector database, no LLM calls anywhere in this package —
see ``README.md`` for the full architecture and where vector search will
eventually plug in.

Usage::

    from app.knowledge.repository import (
        KnowledgeRepository,
        InMemoryKnowledgeRepository,
        FilesystemKnowledgeRepository,
        KnowledgeRepositoryService,
        SearchFilter,
        CKORecord,
    )

    repo = InMemoryKnowledgeRepository()
    record = repo.save(cko)
    repo.find_by_subject(SubjectArea.MATHEMATICS)
"""

from app.knowledge.repository.exceptions.exceptions import (
    CKONotFoundError,
    CKOValidationError,
    DuplicateCKOError,
    KnowledgeRepositoryError,
    RepositoryIOError,
)
from app.knowledge.repository.filesystem.repository import FilesystemKnowledgeRepository
from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.knowledge.repository.memory.repository import InMemoryKnowledgeRepository
from app.knowledge.repository.models.models import CKORecord, SearchFilter, filter_ckos
from app.knowledge.repository.services.repository_service import (
    ImportResult,
    KnowledgeRepositoryService,
    SkippedImport,
)

__all__ = [
    "KnowledgeRepository",
    "InMemoryKnowledgeRepository",
    "FilesystemKnowledgeRepository",
    "KnowledgeRepositoryService",
    "ImportResult",
    "SkippedImport",
    "CKORecord",
    "SearchFilter",
    "filter_ckos",
    "KnowledgeRepositoryError",
    "DuplicateCKOError",
    "CKONotFoundError",
    "CKOValidationError",
    "RepositoryIOError",
]
