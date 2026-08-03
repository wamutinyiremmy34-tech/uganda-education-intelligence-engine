"""
pytest fixtures for RAG validation tests.

Provides two scopes:

``rag_stack`` (session-scoped)
    Loads the SentenceTransformer embedding model once per test session —
    the same lazy-singleton behaviour as production DI — seeds an
    in-memory ChromaDB + temporary filesystem KnowledgeRepository with
    all six Uganda curriculum CKOs, and exposes the wired
    RetrievalService and TutorService for integration assertions.

``rag_tutor_service`` (function-scoped)
    A TutorService using the session-scoped retrieval stack but a fresh
    FakeLLM per test, so each test can configure its own LLM response
    text without mutating shared state.
"""

from __future__ import annotations

import os
import tempfile
from typing import NamedTuple

import pytest

from app.ai.orchestrator.orchestrator import AIOrchestrator
from app.ai.skills.tutor.services.tutor_service import TutorService
from app.engine.llm.base import BaseLLM, GenerateRequest, GenerateResponse, HealthStatus
from app.knowledge.repository.filesystem.repository import FilesystemKnowledgeRepository
from app.retrieval.embeddings.sentence_transformer import SentenceTransformerEmbeddingProvider
from app.retrieval.services.retrieval_service import RetrievalService
from app.retrieval.vectorstore.chroma import ChromaVectorStore

from tests.rag.curriculum_fixtures import (
    make_biology_cko,
    make_chemistry_cko,
    make_english_cko,
    make_geography_cko,
    make_mathematics_cko,
    make_physics_cko,
)


# ── Configurable stub LLM ─────────────────────────────────────────────────────

class CapturingLLM(BaseLLM):
    """
    A stub LLM that:
    - Records every GenerateRequest it receives (for prompt inspection).
    - Returns a caller-configured response text.
    - Can be pointed at a new response between calls via ``set_response()``.
    """

    def __init__(self, response_text: str = "") -> None:
        self._response_text = response_text
        self.requests: list[GenerateRequest] = []

    def set_response(self, text: str) -> None:
        self._response_text = text

    def provider_name(self) -> str:
        return "capturing_stub"

    async def initialize(self) -> None:
        pass

    async def generate(self, request: GenerateRequest) -> GenerateResponse:
        self.requests.append(request)
        return GenerateResponse(
            text=self._response_text,
            model="stub-model",
            provider="capturing_stub",
            prompt_tokens=len(request.prompt.split()),
            completion_tokens=len(self._response_text.split()),
            finish_reason="stop",
        )

    async def health(self) -> HealthStatus:
        return HealthStatus(provider="capturing_stub", model="stub-model", is_healthy=True)


# ── Session-scoped RAG stack ──────────────────────────────────────────────────

class RagStack(NamedTuple):
    retrieval_service: RetrievalService
    tmpdir: str


@pytest.fixture(scope="session")
def rag_stack() -> RagStack:
    """
    Build a complete, seeded RAG stack once per test session.

    Steps:
    1. Load BAAI/bge-small-en-v1.5 (local cache, ~130 MB, loads once).
    2. Create a temporary ChromaDB + filesystem KnowledgeRepository.
    3. Index all six Uganda curriculum CKOs.
    4. Return the wired RetrievalService.
    """
    tmpdir = tempfile.mkdtemp(prefix="ueie_rag_test_")
    chroma_dir = os.path.join(tmpdir, "chroma")
    repo_dir = os.path.join(tmpdir, "repo")
    os.makedirs(repo_dir, exist_ok=True)

    embedding_provider = SentenceTransformerEmbeddingProvider()
    vector_store = ChromaVectorStore(chroma_dir)
    knowledge_repo = FilesystemKnowledgeRepository(repo_dir)
    retrieval_svc = RetrievalService(embedding_provider, vector_store, knowledge_repo)

    for factory in (
        make_mathematics_cko,
        make_biology_cko,
        make_chemistry_cko,
        make_physics_cko,
        make_english_cko,
        make_geography_cko,
    ):
        cko = factory()
        knowledge_repo.save(cko)
        retrieval_svc.index_cko(cko)

    assert retrieval_svc.count() == 6, (
        f"Expected 6 CKOs indexed, got {retrieval_svc.count()}"
    )
    return RagStack(retrieval_service=retrieval_svc, tmpdir=tmpdir)


@pytest.fixture()
def capturing_llm() -> CapturingLLM:
    return CapturingLLM()


@pytest.fixture()
def rag_tutor_service(rag_stack: RagStack, capturing_llm: CapturingLLM) -> TutorService:
    """
    TutorService wired to the real seeded retrieval stack and a
    CapturingLLM — per-function scope so each test gets a fresh LLM
    with clean request history.
    """
    return TutorService(
        orchestrator=AIOrchestrator(),
        retrieval_service=rag_stack.retrieval_service,
        llm_provider=capturing_llm,
        top_k=3,
    )
