"""
retrieval.embeddings — public re-exports.

Usage::

    from app.retrieval.embeddings import BaseEmbeddingProvider, SentenceTransformerEmbeddingProvider
"""

from app.retrieval.embeddings.base import BaseEmbeddingProvider
from app.retrieval.embeddings.cache import DEFAULT_CACHE_SIZE, CachedEmbeddingProvider
from app.retrieval.embeddings.sentence_transformer import (
    DEFAULT_MODEL_NAME,
    SentenceTransformerEmbeddingProvider,
)

__all__ = [
    "DEFAULT_CACHE_SIZE",
    "DEFAULT_MODEL_NAME",
    "BaseEmbeddingProvider",
    "CachedEmbeddingProvider",
    "SentenceTransformerEmbeddingProvider",
]
