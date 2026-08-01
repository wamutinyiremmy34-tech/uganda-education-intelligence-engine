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

Offline mode
------------
Once the model weights are cached locally (``~/.cache/huggingface/hub``),
``local_files_only=True`` tells the Hugging Face hub client to skip all
HTTP calls to check for updates. This reduces cold-start time on the first
``/chat`` request from ~20 seconds (20+ HEAD requests to HuggingFace) to
under 2 seconds. Set the environment variable
``SENTENCE_TRANSFORMERS_FORCE_DOWNLOAD=1`` to bypass this and force a
fresh download (e.g. after a model update).
"""

from __future__ import annotations

import os

from app.retrieval.embeddings.base import BaseEmbeddingProvider
from app.retrieval.models.models import EmbeddingResult
from app.utils.logging import get_logger

logger = get_logger(__name__)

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
        except ImportError as exc:  # pragma: no cover
            raise ImportError(
                "sentence-transformers is required for SentenceTransformerEmbeddingProvider "
                "and should already be declared in this project's dependencies."
            ) from exc

        self._model_name = model_name

        # Use locally cached weights when available to skip 20+ HuggingFace
        # HTTP round-trips on every cold start. Falls back to downloading if
        # the cache is missing (first ever run, or cache was cleared).
        force_download = os.getenv("SENTENCE_TRANSFORMERS_FORCE_DOWNLOAD", "").strip() == "1"
        local_files_only = not force_download

        try:
            self._model = SentenceTransformer(
                model_name,
                device=device,
                local_files_only=local_files_only,
            )
            logger.info(
                "embedding_provider.loaded",
                model=model_name,
                local_files_only=local_files_only,
            )
        except Exception:
            if local_files_only:
                # Cache miss — fall back to downloading from HuggingFace.
                logger.info(
                    "embedding_provider.cache_miss_downloading",
                    model=model_name,
                    message="Local cache not found — downloading from HuggingFace Hub",
                )
                self._model = SentenceTransformer(model_name, device=device, local_files_only=False)
            else:
                raise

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
