"""
FastAPI dependency providers for the Knowledge Acquisition Platform:
the upload registry (bridges HTTP multipart bytes to disk) and
``AcquisitionService`` itself.

Reuses the exact same ``KnowledgeRepository``/``RetrievalService``
singleton getters ``app.api.dependencies.tutor`` already defines — no
second construction of the embedding model, ChromaDB client, or Knowledge
Repository happens here, exactly mirroring ``app.api.dependencies.cbt``'s
established pattern.

``AcquisitionService`` (and its underlying ``AcquisitionProcessor``) is now
built fresh per request, wired to a ``SQLJobRepository`` bound to this
request's SQLAlchemy session — **not** memoised as a module-level
singleton the way it was when its job repository was in-memory. A job
created by one request is still findable by a later request, exactly as
before, because job state now lives in the ``acquisition_jobs`` table
rather than in a shared Python object — memoising the service itself would
mean reusing an already-closed session on every request after the first
(see ``app.api.dependencies.cbt`` for the identical reasoning). The upload
registry remains a genuine long-lived singleton: it wraps a filesystem
path, not a database session, so sharing it across requests is safe and
was never the problem.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.acquisition.jobs.sql import SQLJobRepository
from app.acquisition.processing.processor import AcquisitionProcessor
from app.acquisition.services.acquisition_service import AcquisitionService
from app.acquisition.upload.registry import BaseUploadRegistry, FilesystemUploadRegistry
from app.api.dependencies.db import get_db_session
from app.api.dependencies.tutor import get_knowledge_repository, get_retrieval_service
from app.config.settings import Settings, get_settings
from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.retrieval.services.retrieval_service import RetrievalService

_upload_registry_instance: BaseUploadRegistry | None = None


def get_upload_registry(
    settings: Annotated[Settings, Depends(get_settings)],
) -> BaseUploadRegistry:
    """FastAPI dependency: the process-lifetime filesystem-backed upload registry."""
    global _upload_registry_instance
    if _upload_registry_instance is None:
        _upload_registry_instance = FilesystemUploadRegistry(settings.UPLOADS_DIRECTORY)
    return _upload_registry_instance


def get_acquisition_service(
    knowledge_repository: Annotated[KnowledgeRepository, Depends(get_knowledge_repository)],
    retrieval_service: Annotated[RetrievalService, Depends(get_retrieval_service)],
    session: Annotated[Session, Depends(get_db_session)],
) -> AcquisitionService:
    """FastAPI dependency: an ``AcquisitionService`` wired to the live Knowledge/Retrieval stack and this request's job repository."""
    job_repository = SQLJobRepository(session)
    processor = AcquisitionProcessor(
        knowledge_repository=knowledge_repository,
        retrieval_service=retrieval_service,
        job_repository=job_repository,
    )
    return AcquisitionService(processor=processor)
