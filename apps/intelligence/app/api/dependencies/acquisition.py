"""
FastAPI dependency providers for the Knowledge Acquisition Platform:
the upload registry (bridges HTTP multipart bytes to disk) and
``AcquisitionService`` itself.

Reuses the exact same ``KnowledgeRepository``/``RetrievalService``
singleton getters ``app.api.dependencies.tutor`` already defines — no
second construction of the embedding model, ChromaDB client, or Knowledge
Repository happens here, exactly mirroring ``app.api.dependencies.cbt``'s
established pattern. ``AcquisitionService`` (and its underlying
``AcquisitionProcessor``/job repository) is memoised as a lazy singleton
so a job created by one request is still findable by a later request
within the same process lifetime.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends

from app.acquisition.processing.processor import AcquisitionProcessor
from app.acquisition.services.acquisition_service import AcquisitionService
from app.acquisition.upload.registry import BaseUploadRegistry, FilesystemUploadRegistry
from app.api.dependencies.tutor import get_knowledge_repository, get_retrieval_service
from app.config.settings import Settings, get_settings
from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.retrieval.services.retrieval_service import RetrievalService

_upload_registry_instance: BaseUploadRegistry | None = None
_acquisition_service_instance: AcquisitionService | None = None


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
) -> AcquisitionService:
    """FastAPI dependency: an ``AcquisitionService`` wired to the live Knowledge Repository/Retrieval stack."""
    global _acquisition_service_instance
    if _acquisition_service_instance is None:
        processor = AcquisitionProcessor(
            knowledge_repository=knowledge_repository, retrieval_service=retrieval_service
        )
        _acquisition_service_instance = AcquisitionService(processor=processor)
    return _acquisition_service_instance
