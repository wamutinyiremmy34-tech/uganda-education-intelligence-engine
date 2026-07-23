"""
Shared fixtures for Retrieval Layer tests.

``real_embedding_provider`` is session-scoped because loading
BAAI/bge-small-en-v1.5 takes a few seconds — every test that needs real
semantic behaviour shares one loaded model instead of reloading it per test.
Tests that only need *some* deterministic vector (orchestration/wiring
tests, not semantic-accuracy tests) use ``FakeEmbeddingProvider`` instead,
which is instant and needs no model weights at all.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.knowledge.objects.factory import CKORepository
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.retrieval.embeddings.base import BaseEmbeddingProvider
from app.retrieval.models.models import EmbeddingResult
from app.retrieval.vectorstore.chroma import ChromaVectorStore

CKO_SAMPLES_DIR = (
    Path(__file__).parent.parent.parent / "app" / "knowledge" / "objects" / "samples"
)


class FakeEmbeddingProvider(BaseEmbeddingProvider):
    """
    A fast, deterministic, keyword-bucketed embedding stand-in for tests
    that exercise orchestration (Retriever, RetrievalService) rather than
    real semantic relevance.

    Produces a small one-hot-ish vector per text based on which of a fixed
    set of keywords the text contains — enough for exact-match /
    nearest-neighbour behaviour to be predictable in tests without loading
    any real model.
    """

    _KEYWORDS = ("fraction", "photosynthesis", "geography", "computer", "comprehension")

    def __init__(self) -> None:
        self._model_name = "fake-keyword-embedder"

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def dimensions(self) -> int:
        return len(self._KEYWORDS)

    def embed_text(self, text: str) -> EmbeddingResult:
        return self._embed(text)

    def embed_documents(self, texts: list[str]) -> list[EmbeddingResult]:
        return [self._embed(text) for text in texts]

    def _embed(self, text: str) -> EmbeddingResult:
        lowered = text.lower()
        vector = [1.0 if kw in lowered else 0.0 for kw in self._KEYWORDS]
        if not any(vector):
            vector = [0.1] * len(self._KEYWORDS)
        return EmbeddingResult(
            text=text, vector=vector, model_name=self._model_name, dimensions=len(vector)
        )


@pytest.fixture()
def fake_embedding_provider() -> FakeEmbeddingProvider:
    return FakeEmbeddingProvider()


@pytest.fixture(scope="session")
def real_embedding_provider() -> BaseEmbeddingProvider:
    from app.retrieval.embeddings.sentence_transformer import SentenceTransformerEmbeddingProvider

    return SentenceTransformerEmbeddingProvider()


@pytest.fixture()
def chroma_store(tmp_path: Path) -> ChromaVectorStore:
    return ChromaVectorStore(tmp_path / "chroma-store")


@pytest.fixture()
def sample_ckos() -> list[CanonicalKnowledgeObject]:
    return CKORepository.from_directory(CKO_SAMPLES_DIR).list_all()
