"""
SentenceTransformerEmbeddingProvider — local embedding generation using the
``sentence-transformers`` library.

Default model: ``BAAI/bge-small-en-v1.5`` — a small (~130MB), CPU-friendly,
asymmetric retrieval embedding model. BGE models are asymmetric: the model
card's own usage instructions call for prefixing QUERY text (not
passage/document text) with a fixed instruction string before encoding —
this is what distinguishes ``embed_text()`` (queries) from
``embed_documents()`` (passages) below. This is a documented property of
the model itself (see the model card's "Usage" section), not an invented
behaviour.
"""

from __future__ import annotations

from app.retrieval.embeddings.base import BaseEmbeddingProvider
from app.retrieval.models.models import EmbeddingResult

DEFAULT_MODEL_NAME = "BAAI/bge-small-en-v1.5"

# BAAI/bge-*-en model cards specify this exact instruction prefix for query
# embedding in retrieval tasks; passages/documents are embedded with no
# prefix at all.
_BGE_QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "


class SentenceTransformerEmbeddingProvider(BaseEmbeddingProvider):
    """
    Embedding provider backed by a local
    ``sentence_transformers.SentenceTransformer`` model.

    The model is loaded once at construction time — this can take a few
    seconds and, on first use, downloads model weights from the Hugging
    Face Hub. Instances are intended to be long-lived singletons, not
    constructed per-request.
    """

    def __init__(self, model_name: str = DEFAULT_MODEL_NAME, *, device: str | None = None) -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:  # pragma: no cover - exercised only if the optional dep is missing
            raise ImportError(
                "sentence-transformers is required for SentenceTransformerEmbeddingProvider "
                "and should already be declared in this project's dependencies."
            ) from exc

        self._model_name = model_name
        self._model = SentenceTransformer(model_name, device=device)

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def dimensions(self) -> int:
        return int(self._model.get_embedding_dimension())

    def embed_text(self, text: str) -> EmbeddingResult:
        """Embed a single QUERY string (BGE query instruction applied)."""
        vector = self._model.encode(
            _BGE_QUERY_INSTRUCTION + text, normalize_embeddings=True, convert_to_numpy=True
        )
        return EmbeddingResult(
            text=text,
            vector=vector.tolist(),
            model_name=self._model_name,
            dimensions=len(vector),
        )

    def embed_documents(self, texts: list[str]) -> list[EmbeddingResult]:
        """Embed a batch of PASSAGE/corpus strings (no instruction prefix)."""
        if not texts:
            return []

        vectors = self._model.encode(texts, normalize_embeddings=True, convert_to_numpy=True)
        return [
            EmbeddingResult(
                text=text,
                vector=vector.tolist(),
                model_name=self._model_name,
                dimensions=len(vector),
            )
            for text, vector in zip(texts, vectors, strict=True)
        ]
