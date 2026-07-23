"""
Tests for app.api.dependencies.tutor — the Retrieval/Tutor DI providers.

Loads the real SentenceTransformer embedding model once (module-scoped
settings/tmp directory), mirroring how ``tests/retrieval/conftest.py``
amortises that cost across a fixture rather than paying it per test.
"""

from __future__ import annotations

import pytest

import app.api.dependencies.tutor as tutor_deps
from app.ai.orchestrator.orchestrator import AIOrchestrator
from app.ai.skills.tutor.services.tutor_service import TutorService
from app.config.settings import Settings
from app.knowledge.repository.filesystem.repository import FilesystemKnowledgeRepository
from app.retrieval.embeddings.cache import CachedEmbeddingProvider
from app.retrieval.services.retrieval_service import RetrievalService


@pytest.fixture(scope="module", autouse=True)
def _reset_singletons_once() -> None:
    """
    A clean slate at the start of this module only — not per test.

    These singletons wrap a real embedding model load (a few seconds);
    resetting per-test would pay that cost repeatedly for no additional
    coverage, since memoisation is verified within each test by calling
    twice and comparing identity, not by forcing a fresh load every time.
    """
    tutor_deps._embedding_provider_instance = None
    tutor_deps._knowledge_repository_instance = None
    tutor_deps._retrieval_service_instance = None


@pytest.fixture(scope="module")
def settings(tmp_path_factory: pytest.TempPathFactory) -> Settings:
    tmp_path = tmp_path_factory.mktemp("tutor-deps")
    return Settings(
        CHROMA_PERSIST_DIRECTORY=str(tmp_path / "chroma"),
        KNOWLEDGE_REPOSITORY_DIRECTORY=str(tmp_path / "knowledge"),
    )


class TestGetEmbeddingProvider:
    def test_returns_a_cached_provider(self, settings: Settings) -> None:
        provider = tutor_deps.get_embedding_provider(settings)
        assert isinstance(provider, CachedEmbeddingProvider)

    def test_is_memoised_across_calls(self, settings: Settings) -> None:
        first = tutor_deps.get_embedding_provider(settings)
        second = tutor_deps.get_embedding_provider(settings)
        assert first is second


class TestGetKnowledgeRepository:
    def test_returns_a_filesystem_repository(self, settings: Settings) -> None:
        repository = tutor_deps.get_knowledge_repository(settings)
        assert isinstance(repository, FilesystemKnowledgeRepository)

    def test_is_memoised_across_calls(self, settings: Settings) -> None:
        first = tutor_deps.get_knowledge_repository(settings)
        second = tutor_deps.get_knowledge_repository(settings)
        assert first is second


class TestGetRetrievalService:
    def test_returns_a_retrieval_service(self, settings: Settings) -> None:
        embedding_provider = tutor_deps.get_embedding_provider(settings)
        knowledge_repository = tutor_deps.get_knowledge_repository(settings)

        service = tutor_deps.get_retrieval_service(settings, embedding_provider, knowledge_repository)

        assert isinstance(service, RetrievalService)

    def test_is_memoised_across_calls(self, settings: Settings) -> None:
        embedding_provider = tutor_deps.get_embedding_provider(settings)
        knowledge_repository = tutor_deps.get_knowledge_repository(settings)

        first = tutor_deps.get_retrieval_service(settings, embedding_provider, knowledge_repository)
        second = tutor_deps.get_retrieval_service(settings, embedding_provider, knowledge_repository)

        assert first is second


class TestGetAiOrchestrator:
    def test_returns_a_new_orchestrator(self) -> None:
        assert isinstance(tutor_deps.get_ai_orchestrator(), AIOrchestrator)


class TestGetTutorService:
    def test_wires_everything_together(self, settings: Settings) -> None:
        embedding_provider = tutor_deps.get_embedding_provider(settings)
        knowledge_repository = tutor_deps.get_knowledge_repository(settings)
        retrieval_service = tutor_deps.get_retrieval_service(settings, embedding_provider, knowledge_repository)
        orchestrator = tutor_deps.get_ai_orchestrator()

        from app.engine.llm.gemma import GemmaProvider

        service = tutor_deps.get_tutor_service(GemmaProvider(settings=settings), retrieval_service, orchestrator)

        assert isinstance(service, TutorService)
