"""
retrieval.vectorstore — public re-exports.

Usage::

    from app.retrieval.vectorstore import (
        BaseVectorStore, ChromaVectorStore,
        VectorStoreError, CollectionNotFoundError, DuplicateVectorError, VectorNotFoundError,
    )
"""

from app.retrieval.vectorstore.base import BaseVectorStore
from app.retrieval.vectorstore.chroma import ChromaVectorStore
from app.retrieval.vectorstore.exceptions import (
    CollectionNotFoundError,
    DuplicateVectorError,
    VectorNotFoundError,
    VectorStoreError,
)

__all__ = [
    "BaseVectorStore",
    "ChromaVectorStore",
    "VectorStoreError",
    "CollectionNotFoundError",
    "DuplicateVectorError",
    "VectorNotFoundError",
]
