"""
FastAPI dependency providers for the Educational Intelligence pipeline:
embeddings, the vector store, the Knowledge Repository, Retrieval, the
(new, deterministic-planning) AI Orchestrator, and TutorService.

Unlike ``app.api.dependencies.llm`` (whose LLM provider singleton is
constructed eagerly during ``app/main.py``'s lifespan startup), the
heavier resources here — the embedding model in particular, which can
take a few seconds to load its weights — are constructed **lazily**, on
first use, and memoised in a module-level singleton from then on. This
keeps every *unrelated* test that spins up the app via ``create_app()``
(health checks, stub endpoints, ...) fast, since none of them ever touch
these dependencies; only a request that actually reaches ``/chat`` pays
the one-time load cost. Tests for the chat endpoint itself override these
dependencies via FastAPI's ``app.dependency_overrides`` rather than
waiting on the real model.

Every collaborator constructed here is one already built and tested
elsewhere in this codebase — this module only wires them together for
the FastAPI DI layer; see each import's own package for the real
implementation.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends

from app.ai.orchestrator.orchestrator import AIOrchestrator
from app.ai.skills.tutor.services.tutor_service import TutorService
from app.api.dependencies.llm import get_llm_provider
from app.config.settings import Settings, get_settings
from app.engine.llm.base import BaseLLM
from app.knowledge.repository.filesystem.repository import FilesystemKnowledgeRepository
from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.retrieval.embeddings.base import BaseEmbeddingProvider
from app.retrieval.embeddings.cache import CachedEmbeddingProvider
from app.retrieval.embeddings.sentence_transformer import SentenceTransformerEmbeddingProvider
from app.retrieval.services.retrieval_service import RetrievalService
from app.retrieval.vectorstore.chroma import ChromaVectorStore
from app.utils.logging import get_logger

logger = get_logger(__name__)

# Lazily-constructed, memoised singletons — see the module docstring for why.
_embedding_provider_instance: BaseEmbeddingProvider | None = None
_knowledge_repository_instance: KnowledgeRepository | None = None
_retrieval_service_instance: RetrievalService | None = None


def get_embedding_provider(
    settings: Annotated[Settings, Depends(get_settings)],
) -> BaseEmbeddingProvider:
    """FastAPI dependency: a cached SentenceTransformer embedding provider, loaded once."""
    global _embedding_provider_instance
    if _embedding_provider_instance is None:
        logger.info("tutor_dependencies.loading_embedding_model", model=settings.EMBEDDING_MODEL_NAME)
        base_provider = SentenceTransformerEmbeddingProvider(settings.EMBEDDING_MODEL_NAME)
        _embedding_provider_instance = CachedEmbeddingProvider(base_provider, max_size=settings.EMBEDDING_CACHE_SIZE)
    return _embedding_provider_instance


def get_knowledge_repository(
    settings: Annotated[Settings, Depends(get_settings)],
) -> KnowledgeRepository:
    """FastAPI dependency: the filesystem-backed Knowledge Repository, constructed once."""
    global _knowledge_repository_instance
    if _knowledge_repository_instance is None:
        _knowledge_repository_instance = FilesystemKnowledgeRepository(settings.KNOWLEDGE_REPOSITORY_DIRECTORY)
    return _knowledge_repository_instance


def get_retrieval_service(
    settings: Annotated[Settings, Depends(get_settings)],
    embedding_provider: Annotated[BaseEmbeddingProvider, Depends(get_embedding_provider)],
    knowledge_repository: Annotated[KnowledgeRepository, Depends(get_knowledge_repository)],
) -> RetrievalService:
    """FastAPI dependency: RetrievalService backed by a persistent ChromaDB client, constructed once."""
    global _retrieval_service_instance
    if _retrieval_service_instance is None:
        vector_store = ChromaVectorStore(settings.CHROMA_PERSIST_DIRECTORY)
        _retrieval_service_instance = RetrievalService(embedding_provider, vector_store, knowledge_repository)
    return _retrieval_service_instance


def get_ai_orchestrator() -> AIOrchestrator:
    """
    FastAPI dependency: a new ``app.ai.orchestrator.AIOrchestrator`` per
    request — deterministic planning only, no I/O, so a fresh instance per
    request is cheap and keeps this stateless.
    """
    return AIOrchestrator()


def get_tutor_service(
    llm: Annotated[BaseLLM, Depends(get_llm_provider)],
    retrieval_service: Annotated[RetrievalService, Depends(get_retrieval_service)],
    orchestrator: Annotated[AIOrchestrator, Depends(get_ai_orchestrator)],
) -> TutorService:
    """FastAPI dependency: a ``TutorService`` wired to the live LLM/Retrieval/Orchestrator stack."""
    return TutorService(orchestrator=orchestrator, retrieval_service=retrieval_service, llm_provider=llm)
