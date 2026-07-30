"""
Knowledge v1 routes.

Real, working routes (backed by ``app.acquisition.AcquisitionService`` —
see ``app/api/dependencies/acquisition.py``):
    POST /knowledge/upload           — register a raw file for later processing
    POST /knowledge/process          — run the full pipeline over one uploaded document
    POST /knowledge/batch            — run the full pipeline over several uploaded documents
    GET  /knowledge/jobs             — list acquisition jobs
    GET  /knowledge/jobs/{id}        — one acquisition job's status/detail
    POST /knowledge/jobs/{id}/retry  — re-run a failed job's original upload
    GET  /knowledge/statistics       — aggregate Knowledge Acquisition Platform statistics

``/process`` and ``/batch`` auto-approve and auto-embed any job whose
quality gate passes (``AcquisitionService.ingest_file_auto``/
``ingest_files_auto``) — the fully automatic Extract→Clean→Detect→
Generate→Store→Embed→Index pipeline. A job that fails, or passes
GENERATED but fails its quality gate, is left at whatever state it
reached; nothing here silently drops or hides a failure — see
``KnowledgeProcessResponseData.errors``/``warnings``.

Every route above is gated to ``teacher``/``administrator``/
``super_administrator`` (``require_minimum_role(UserRole.TEACHER)``) — this
is the whole Knowledge Acquisition Platform's write/management surface,
previously reachable by any unauthenticated caller (see the
pre-implementation deployment audit). ``POST /upload`` is additionally
rate-limited (``Settings.RATE_LIMIT_UPLOAD``) — the most expensive and
storage-exhaustion-prone route in this router.

Still contract-only stubs (see ``app/api/v1/_stubs.py``), unrelated to
this milestone: GET /knowledge (listing published CKOs directly) and
GET /knowledge/{id} (CKO detail by id) — reading *published* CKOs is a
distinct, intentionally public concern from the acquisition pipeline that
produces them, so these two stay unauthenticated.
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status

from app.acquisition.jobs.exceptions import JobNotFoundError
from app.acquisition.models.models import AcquisitionJob
from app.acquisition.services.acquisition_service import AcquisitionService
from app.acquisition.upload.registry import BaseUploadRegistry
from app.api.dependencies.acquisition import get_acquisition_service, get_upload_registry
from app.api.dependencies.auth import require_minimum_role
from app.api.v1._stubs import NOT_IMPLEMENTED_RESPONSES, not_implemented
from app.api.v1.responses import PaginationResponse, SuccessResponse
from app.api.v1.schemas.knowledge import (
    AcquisitionJobData,
    KnowledgeBatchRequest,
    KnowledgeBatchResponseData,
    KnowledgeDetailResponseData,
    KnowledgeJobListResponseData,
    KnowledgeListItem,
    KnowledgeProcessRequest,
    KnowledgeProcessResponseData,
    KnowledgeStatisticsResponseData,
    KnowledgeUploadResponseData,
)
from app.auth.models.enums import UserRole
from app.core.rate_limit import limiter, upload_limit

_require_content_manager = Depends(require_minimum_role(UserRole.TEACHER))

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


def _to_job_data(job: AcquisitionJob) -> AcquisitionJobData:
    return AcquisitionJobData(
        job_id=job.job_id,
        batch_id=job.batch_id,
        status=job.status.value,
        filename=job.upload.original_filename,
        detected_format=job.detected_format.value if job.detected_format is not None else None,
        cko_ids=[cko.cko_id for cko in job.generated_ckos],
        quality_score=job.quality_score.overall_score if job.quality_score is not None else None,
        quality_passed=job.quality_score.passed if job.quality_score is not None else None,
        errors=job.errors,
        warnings=job.warnings,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


def _resolve_stored_path(registry: BaseUploadRegistry, document_id: str) -> str:
    uploaded = registry.get(document_id)
    if uploaded is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown document_id '{document_id}' — upload it first via POST /knowledge/upload.",
        )
    return uploaded.stored_path


@router.post(
    "/upload",
    response_model=SuccessResponse[KnowledgeUploadResponseData],
    summary="Upload a source curriculum document",
    dependencies=[_require_content_manager],
)
@limiter.limit(upload_limit)
async def upload(
    request: Request,
    registry: Annotated[BaseUploadRegistry, Depends(get_upload_registry)],
    file: UploadFile = File(...),
) -> SuccessResponse[KnowledgeUploadResponseData]:
    """Persist a raw source document (PDF/DOCX/TXT/Markdown) and register it for later processing."""
    content = await file.read()
    uploaded = registry.register(file.filename or "upload", content)
    return SuccessResponse(
        data=KnowledgeUploadResponseData(
            document_id=uploaded.upload_id, filename=uploaded.original_filename, status="received"
        )
    )


@router.post(
    "/process",
    response_model=SuccessResponse[KnowledgeProcessResponseData],
    summary="Process an uploaded document into Canonical Knowledge Objects",
    dependencies=[_require_content_manager],
)
async def process(
    request: KnowledgeProcessRequest,
    registry: Annotated[BaseUploadRegistry, Depends(get_upload_registry)],
    service: Annotated[AcquisitionService, Depends(get_acquisition_service)],
) -> SuccessResponse[KnowledgeProcessResponseData]:
    """Run the curriculum pipeline + CKO generator over a previously uploaded document, end to end."""
    stored_path = _resolve_stored_path(registry, request.document_id)
    job = service.ingest_file_auto(stored_path)
    return SuccessResponse(
        data=KnowledgeProcessResponseData(
            document_id=request.document_id,
            status=job.status.value,
            cko_ids=[cko.cko_id for cko in job.generated_ckos],
            quality_score=job.quality_score.overall_score if job.quality_score is not None else None,
            quality_passed=job.quality_score.passed if job.quality_score is not None else None,
            warnings=job.warnings,
            errors=job.errors,
        )
    )


@router.post(
    "/batch",
    response_model=SuccessResponse[KnowledgeBatchResponseData],
    summary="Process multiple previously uploaded documents as one batch",
    dependencies=[_require_content_manager],
)
async def batch_process(
    request: KnowledgeBatchRequest,
    registry: Annotated[BaseUploadRegistry, Depends(get_upload_registry)],
    service: Annotated[AcquisitionService, Depends(get_acquisition_service)],
) -> SuccessResponse[KnowledgeBatchResponseData]:
    """Run the full pipeline over several previously uploaded documents, grouped under one batch id."""
    stored_paths: list[Path | str] = [
        _resolve_stored_path(registry, document_id) for document_id in request.document_ids
    ]
    batch = service.ingest_files_auto(stored_paths)
    return SuccessResponse(data=KnowledgeBatchResponseData(batch_id=batch.batch_id, job_ids=batch.job_ids))


@router.get(
    "/jobs",
    response_model=SuccessResponse[KnowledgeJobListResponseData],
    summary="List acquisition jobs",
    dependencies=[_require_content_manager],
)
async def list_jobs(
    service: Annotated[AcquisitionService, Depends(get_acquisition_service)],
    status_filter: Annotated[str | None, Query(alias="status")] = None,
) -> SuccessResponse[KnowledgeJobListResponseData]:
    """List every acquisition job, most recently created first, optionally filtered by lifecycle status."""
    jobs = service.job_repository.list_all()
    if status_filter is not None:
        jobs = [job for job in jobs if job.status.value == status_filter]
    jobs = sorted(jobs, key=lambda job: job.created_at, reverse=True)
    return SuccessResponse(data=KnowledgeJobListResponseData(jobs=[_to_job_data(job) for job in jobs], total=len(jobs)))


@router.get(
    "/jobs/{id}",
    response_model=SuccessResponse[AcquisitionJobData],
    summary="Get one acquisition job's status/detail",
    dependencies=[_require_content_manager],
)
async def get_job(
    id: str,
    service: Annotated[AcquisitionService, Depends(get_acquisition_service)],
) -> SuccessResponse[AcquisitionJobData]:
    """Fetch one acquisition job's current lifecycle status, generated CKOs, and any errors/warnings."""
    job = service.get_job(id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Job '{id}' not found.")
    return SuccessResponse(data=_to_job_data(job))


@router.post(
    "/jobs/{id}/retry",
    response_model=SuccessResponse[AcquisitionJobData],
    summary="Retry a failed acquisition job",
    dependencies=[_require_content_manager],
)
async def retry_job(
    id: str,
    service: Annotated[AcquisitionService, Depends(get_acquisition_service)],
) -> SuccessResponse[AcquisitionJobData]:
    """Re-run a failed job's original upload through the pipeline as a new job."""
    try:
        job = service.retry_job(id)
    except JobNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return SuccessResponse(data=_to_job_data(job))


@router.get(
    "/statistics",
    response_model=SuccessResponse[KnowledgeStatisticsResponseData],
    summary="Aggregate Knowledge Acquisition Platform statistics",
    dependencies=[_require_content_manager],
)
async def statistics(
    service: Annotated[AcquisitionService, Depends(get_acquisition_service)],
) -> SuccessResponse[KnowledgeStatisticsResponseData]:
    """Documents processed, CKOs generated, subjects/classes detected, duplicates, quality, embedding status, failures."""
    stats = service.get_statistics()
    return SuccessResponse(data=KnowledgeStatisticsResponseData(**stats.model_dump()))


@router.get(
    "",
    response_model=PaginationResponse[KnowledgeListItem],
    responses=NOT_IMPLEMENTED_RESPONSES,
    summary="List Canonical Knowledge Objects",
)
async def list_knowledge(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> PaginationResponse[KnowledgeListItem]:
    """
    List CKOs, paginated. Contract only: intended to query a
    ``KnowledgeRepository`` — always returns 501.
    """
    not_implemented("Knowledge listing")


@router.get(
    "/{id}",
    response_model=SuccessResponse[KnowledgeDetailResponseData],
    responses=NOT_IMPLEMENTED_RESPONSES,
    summary="Get a single Canonical Knowledge Object",
)
async def get_knowledge(id: str) -> SuccessResponse[KnowledgeDetailResponseData]:
    """Fetch one CKO's detail view by id. Contract only — always returns 501."""
    not_implemented("Knowledge detail lookup")
