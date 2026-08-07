"""
BaseVectorStore — abstract contract every vector store backend must
implement.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.retrieval.models.models import VectorDocument, VectorSearchMatch


class BaseVectorStore(ABC):
    """
    Abstract base class for vector store backends.

    ``create_collection`` is idempotent (get-or-create) — calling it twice
    for the same name is not an error. ``add_documents`` rejects ids that
    already exist (raise ``DuplicateVectorError``); ``update_documents``
    requires the ids to already exist (raise ``VectorNotFoundError``) —
    mirroring the ``save()``/``update()`` distinction already used by
    ``app.knowledge.repository.KnowledgeRepository``, so the two subsystems
    read consistently.
    """

    @abstractmethod
    def create_collection(self, name: str) -> None:
        """Create *name* if it does not already exist; no-op otherwise."""
        ...

    @abstractmethod
    def add_documents(self, collection_name: str, documents: list[VectorDocument]) -> None:
        """
        Add new documents to a collection.

        Raises:
            CollectionNotFoundError: If *collection_name* has not been created.
            DuplicateVectorError: If any document id already exists in the collection.
        """
        ...

    @abstractmethod
    def update_documents(self, collection_name: str, documents: list[VectorDocument]) -> None:
        """
        Overwrite existing documents in a collection.

        Raises:
            CollectionNotFoundError: If *collection_name* has not been created.
            VectorNotFoundError: If any document id does not already exist.
        """
        ...

    @abstractmethod
    def delete_documents(self, collection_name: str, ids: list[str]) -> None:
        """
        Remove documents by id.

        Ids that don't exist are silently ignored — delete is idempotent,
        matching ``KnowledgeRepository.delete()``'s non-raising-on-absence
        convention.

        Raises:
            CollectionNotFoundError: If *collection_name* has not been created.
        """
        ...

    @abstractmethod
    def search(
        self,
        collection_name: str,
        query_embedding: list[float],
        top_k: int = 5,
        where: dict[str, Any] | None = None,
    ) -> list[VectorSearchMatch]:
        """
        Return the *top_k* nearest neighbours to *query_embedding*, ordered
        most-similar first.

        Args:
            where: Optional metadata equality filter (backend-specific
                shape — e.g. Chroma's ``where`` dict), applied before
                similarity ranking so it never counts against *top_k*.

        Raises:
            CollectionNotFoundError: If *collection_name* has not been created.
        """
        ...

    @abstractmethod
    def count(self, collection_name: str) -> int:
        """
        Number of documents stored in *collection_name*.

        Raises:
            CollectionNotFoundError: If *collection_name* has not been created.
        """
        ...

    @abstractmethod
    def get_ids(self, collection_name: str, ids: list[str]) -> set[str]:
        """
        Return the subset of *ids* that currently exist in *collection_name*.

        An id-existence check, not a document fetch — used by callers that
        only need to know indexed/not-indexed status (e.g. a CKO detail
        view) without paying for embeddings/documents/metadata they'd throw
        away.

        Raises:
            CollectionNotFoundError: If *collection_name* has not been created.
        """
        ...
