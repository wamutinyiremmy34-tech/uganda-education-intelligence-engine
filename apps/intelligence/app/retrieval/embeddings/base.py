"""
BaseEmbeddingProvider — abstract contract for turning text into vectors.

Deliberately synchronous (``def``, not ``async def``), unlike
``app.engine.llm.base.BaseLLM``: local embedding inference is CPU/GPU-bound
compute, not network I/O — there is nothing to ``await``. ``BaseLLM`` is
async because it wraps a genuine remote API call; wrapping a blocking local
model call in ``async def`` without offloading it to a thread would be
misleading, so this contract stays synchronous.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.retrieval.models.models import EmbeddingResult


class BaseEmbeddingProvider(ABC):
    """
    Abstract base class for embedding providers.

    Concrete providers MUST implement:
      - ``model_name`` / ``dimensions`` — identify what produced the vectors
      - ``embed_text``                  — embed a single QUERY string
      - ``embed_documents``               — embed a batch of PASSAGE/corpus strings

    ``embed_text`` and ``embed_documents`` are kept as two distinct methods
    (not one overloaded method) because asymmetric embedding models —
    including this package's default, BAAI/bge-small-en-v1.5 — encode
    queries and passages differently. Callers must not use ``embed_text``
    for corpus documents or ``embed_documents`` for a query; see
    ``SentenceTransformerEmbeddingProvider`` for the concrete difference.
    """

    @property
    @abstractmethod
    def model_name(self) -> str:
        """The identifier of the underlying embedding model."""
        ...

    @property
    @abstractmethod
    def dimensions(self) -> int:
        """The length of every vector this provider produces."""
        ...

    @abstractmethod
    def embed_text(self, text: str) -> EmbeddingResult:
        """Embed a single query string."""
        ...

    @abstractmethod
    def embed_documents(self, texts: list[str]) -> list[EmbeddingResult]:
        """Embed a batch of corpus/passage strings, in order."""
        ...
