"""
FastAPI dependency provider for CBTService.

Reuses the exact same ``AIOrchestrator``/``RetrievalService`` singleton
getters ``app.api.dependencies.tutor`` already defines — no second
construction of the embedding model, ChromaDB client, or Knowledge
Repository happens here. The CBT answer-key repository
(``InMemoryCBTRepository``) is memoised the same lazy-singleton way, so
a test's generated CBT stays retrievable when it later submits answers
within the same process.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends

from app.ai.orchestrator.orchestrator import AIOrchestrator
from app.ai.skills.cbt.services.cbt_service import CBTService
from app.ai.skills.cbt.services.repository import BaseCBTRepository, InMemoryCBTRepository
from app.api.dependencies.tutor import get_ai_orchestrator, get_retrieval_service
from app.retrieval.services.retrieval_service import RetrievalService

_cbt_repository_instance: BaseCBTRepository | None = None


def get_cbt_repository() -> BaseCBTRepository:
    """FastAPI dependency: the process-lifetime in-memory CBT answer-key store."""
    global _cbt_repository_instance
    if _cbt_repository_instance is None:
        _cbt_repository_instance = InMemoryCBTRepository()
    return _cbt_repository_instance


def get_cbt_service(
    orchestrator: Annotated[AIOrchestrator, Depends(get_ai_orchestrator)],
    retrieval_service: Annotated[RetrievalService, Depends(get_retrieval_service)],
    cbt_repository: Annotated[BaseCBTRepository, Depends(get_cbt_repository)],
) -> CBTService:
    """FastAPI dependency: a ``CBTService`` wired to the live Retrieval/Orchestrator stack."""
    return CBTService(orchestrator=orchestrator, retrieval_service=retrieval_service, cbt_repository=cbt_repository)
