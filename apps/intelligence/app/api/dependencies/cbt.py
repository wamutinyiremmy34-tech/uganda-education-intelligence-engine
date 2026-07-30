"""
FastAPI dependency provider for CBTService.

Reuses the exact same ``AIOrchestrator``/``RetrievalService`` singleton
getters ``app.api.dependencies.tutor`` already defines — no second
construction of the embedding model, ChromaDB client, or Knowledge
Repository happens here.

The CBT answer-key repository is now ``SQLCBTRepository`` (backed by the
``generated_cbts`` table), built fresh per request from this request's
SQLAlchemy session — **not** memoised as a module-level singleton like the
other dependencies in this file. A SQLAlchemy ``Session`` is closed at the
end of the request that created it (see
``app.api.dependencies.db.get_db_session``); caching a repository bound to
it would mean every request after the first one that built the singleton
reuses an already-closed session. Construction itself is cheap (no I/O, no
model loading), so building it fresh per request costs nothing — unlike
the embedding model or LLM client, which are the actually-expensive
things this module intentionally keeps as long-lived singletons.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.ai.orchestrator.orchestrator import AIOrchestrator
from app.ai.skills.cbt.services.cbt_service import CBTService
from app.ai.skills.cbt.services.repository import BaseCBTRepository
from app.ai.skills.cbt.services.sql_repository import SQLCBTRepository
from app.api.dependencies.db import get_db_session
from app.api.dependencies.tutor import get_ai_orchestrator, get_retrieval_service
from app.retrieval.services.retrieval_service import RetrievalService


def get_cbt_repository(session: Annotated[Session, Depends(get_db_session)]) -> BaseCBTRepository:
    """FastAPI dependency: a ``SQLCBTRepository`` bound to this request's session."""
    return SQLCBTRepository(session)


def get_cbt_service(
    orchestrator: Annotated[AIOrchestrator, Depends(get_ai_orchestrator)],
    retrieval_service: Annotated[RetrievalService, Depends(get_retrieval_service)],
    cbt_repository: Annotated[BaseCBTRepository, Depends(get_cbt_repository)],
) -> CBTService:
    """FastAPI dependency: a ``CBTService`` wired to the live Retrieval/Orchestrator stack."""
    return CBTService(orchestrator=orchestrator, retrieval_service=retrieval_service, cbt_repository=cbt_repository)
