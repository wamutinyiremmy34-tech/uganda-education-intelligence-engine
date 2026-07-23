"""
Vector store exception hierarchy.
"""

from __future__ import annotations


class VectorStoreError(Exception):
    """Base class for every error raised by a vector store backend."""


class CollectionNotFoundError(VectorStoreError):
    """Raised when an operation targets a collection that was never created."""

    def __init__(self, name: str) -> None:
        self.collection_name = name
        super().__init__(f"Collection '{name}' does not exist. Call create_collection() first.")


class DuplicateVectorError(VectorStoreError):
    """
    Raised by ``add_documents`` when one or more ids already exist in the
    collection — mirrors ``DuplicateCKOError`` in the Knowledge Repository.
    """

    def __init__(self, collection_name: str, ids: list[str]) -> None:
        self.collection_name = collection_name
        self.ids = ids
        super().__init__(
            f"Document id(s) already exist in collection '{collection_name}': {ids}. "
            "Use update_documents() to overwrite them."
        )


class VectorNotFoundError(VectorStoreError):
    """
    Raised by ``update_documents`` when one or more ids do not yet exist —
    mirrors ``CKONotFoundError`` in the Knowledge Repository.
    """

    def __init__(self, collection_name: str, ids: list[str]) -> None:
        self.collection_name = collection_name
        self.ids = ids
        super().__init__(
            f"Document id(s) not found in collection '{collection_name}': {ids}. "
            "Use add_documents() to create them first."
        )
