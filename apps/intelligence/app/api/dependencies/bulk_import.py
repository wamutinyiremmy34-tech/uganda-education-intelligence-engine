"""
FastAPI dependency provider for the Bulk JSON Import Engine
(``POST /api/v1/knowledge/import-json``).

Reuses the exact same ``KnowledgeRepository``/``RetrievalService`` singleton
getters ``app.api.dependencies.tutor`` already defines — no second
construction of the embedding model, ChromaDB client, or Knowledge
Repository — mirroring ``app.api.dependencies.acquisition``'s established
reasoning. ``JsonKnowledgeImportService`` itself holds no request-scoped
resource (no DB session — bulk-imported CKOs are tracked only in the
Knowledge Repository/ChromaDB, not in a SQL jobs table), so it's built
fresh per request.

``get_import_job_repository`` is separate: it backs the persisted *run
history* of ``POST /knowledge/import-json`` calls (``GET
/knowledge/import-history*``, see ``app.knowledge.bulk_import.history``) —
a SQL-backed concern the import engine itself doesn't need to know about,
mirroring how ``app.api.dependencies.acquisition.get_acquisition_service``
separately wires a ``SQLJobRepository`` bound to this request's session.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.api.dependencies.db import get_db_session
from app.api.dependencies.tutor import get_knowledge_repository, get_retrieval_service
from app.config.settings import Settings, get_settings
from app.knowledge.bulk_import.history.repository import BaseImportJobRepository
from app.knowledge.bulk_import.history.sql import SQLImportJobRepository
from app.knowledge.bulk_import.service import JsonKnowledgeImportService
from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.retrieval.services.retrieval_service import RetrievalService


def get_import_job_repository(session: Annotated[Session, Depends(get_db_session)]) -> BaseImportJobRepository:
    """FastAPI dependency: a ``SQLImportJobRepository`` bound to this request's session."""
    return SQLImportJobRepository(session)


def get_json_import_service(
    settings: Annotated[Settings, Depends(get_settings)],
    knowledge_repository: Annotated[KnowledgeRepository, Depends(get_knowledge_repository)],
    retrieval_service: Annotated[RetrievalService, Depends(get_retrieval_service)],
) -> JsonKnowledgeImportService:
    """FastAPI dependency: a ``JsonKnowledgeImportService`` wired to the live Knowledge/Retrieval stack."""
    return JsonKnowledgeImportService(
        knowledge_repository,
        retrieval_service,
        embedding_batch_size=settings.IMPORT_EMBEDDING_BATCH_SIZE,
        deep_duplicate_scan=settings.IMPORT_DEEP_DUPLICATE_SCAN,
    )
