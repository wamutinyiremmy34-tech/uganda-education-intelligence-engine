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
    POST /knowledge/import-json      — bulk-import already-generated CKO JSON (bypasses acquisition entirely)

``/process`` and ``/batch`` auto-approve and auto-embed any job whose
quality gate passes (``AcquisitionService.ingest_file_auto``/
``ingest_files_auto``) — the fully automatic Extract→Clean→Detect→
Generate→Store→Embed→Index pipeline. A job that fails, or passes
GENERATED but fails its quality gate, is left at whatever state it
reached; nothing here silently drops or hides a failure — see
``KnowledgeProcessResponseData.errors``/``warnings``.

Every route above except ``/import-json`` is gated to ``teacher``/
``administrator``/``super_administrator`` (``require_minimum_role(UserRole.TEACHER)``)
— this is the whole Knowledge Acquisition Platform's write/management
surface, previously reachable by any unauthenticated caller (see the
pre-implementation deployment audit). ``POST /upload`` is additionally
rate-limited (``Settings.RATE_LIMIT_UPLOAD``) — the most expensive and
storage-exhaustion-prone route in this router, until ``/import-json``.

``POST /knowledge/import-json`` is ``super_administrator``-only
(``require_minimum_role(UserRole.SUPER_ADMINISTRATOR)``) — stricter than
every other route here — and is a separate engine
(``app.knowledge.bulk_import``) for already-generated CKO JSON that
bypasses the document-extraction/quality-gate pipeline entirely. See
``app/knowledge/bulk_import/README.md``. Every completed run is persisted
(``app.knowledge.bulk_import.history``) and surfaced via
``GET /knowledge/import-history``/``GET /knowledge/import-history/{id}``.

Knowledge Management Dashboard routes — the CKO listing/detail/mutation
group, the vector store introspection group, analytics, and settings
(all below the acquisition-pipeline routes in this file) — are also
real, and also ``super_administrator``-only:

    GET    /knowledge                    — paginated, filtered, sorted CKO listing
    GET    /knowledge/{id}               — one CKO's full detail view
    PATCH  /knowledge/{id}               — metadata-only update (never touches embeddings)
    DELETE /knowledge/{id}               — delete from the Knowledge Repository and the vector store
    POST   /knowledge/{id}/reindex       — re-embed and overwrite this CKO's vector
    DELETE /knowledge/{id}/vector        — remove this CKO's vector only; repository entry untouched
    GET    /knowledge/vector/statistics  — collection/embedding-model/vector-count/disk/health snapshot
    GET    /knowledge/import-history     — paginated, persisted bulk-import run history
    GET    /knowledge/import-history/{id}— one persisted bulk-import run
    GET    /knowledge/analytics          — subject/topic/grade/status distributions, growth, rates
    GET    /knowledge/settings           — live import/rate-limit configuration

``GET /knowledge`` and ``GET /knowledge/{id}`` were originally left as
unauthenticated contract-only stubs, on the premise that reading
*published* CKOs is a distinct, intentionally public concern from the
acquisition pipeline that produces them. That public-catalog feature was
never built. What this milestone implements instead — at the same two
routes — is the Knowledge Management Dashboard's admin surface (listing,
inspecting, editing, deleting, and reindexing CKOs), which is squarely an
administrative concern, not a public one. Every route in this group is
therefore gated the same way as ``/import-json``: ``super_administrator``
only. A future milestone that wants a genuinely public read-only catalog
should add new, separate, unauthenticated routes for it rather than
reopening these.
"""

# Deliberately NOT using `from __future__ import annotations` (unlike most
# modules in this codebase): with PEP 563 deferred annotations, slowapi's
# `@limiter.limit` wrapper (defined inside slowapi's own module, so its
# `__globals__` is slowapi's module dict, not this one) fails to resolve
# `UploadFile` — FastAPI ends up with an unresolved `ForwardRef('UploadFile')`
# for `POST /upload`'s and `POST /import-json`'s `File(...)` parameters and
# raises at import time. Keeping annotations eager here means they're real
# type objects by the time `@limiter.limit` sees them, sidestepping the
# problem entirely.
from collections import Counter
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from math import ceil
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status

from app.acquisition.jobs.exceptions import JobNotFoundError
from app.acquisition.models.models import AcquisitionJob
from app.acquisition.services.acquisition_service import AcquisitionService
from app.acquisition.upload.registry import BaseUploadRegistry
from app.api.dependencies.acquisition import get_acquisition_service, get_upload_registry
from app.api.dependencies.auth import get_current_user, require_minimum_role
from app.api.dependencies.bulk_import import get_import_job_repository, get_json_import_service
from app.api.dependencies.tutor import (
    get_embedding_provider,
    get_knowledge_repository,
    get_retrieval_service,
)
from app.api.v1.responses import PaginationMeta, PaginationResponse, SuccessResponse
from app.api.v1.schemas.knowledge import (
    AcquisitionJobData,
    ImportJobRecordData,
    ImportReportData,
    KnowledgeAnalyticsResponseData,
    KnowledgeAnalyticsTimePoint,
    KnowledgeBatchRequest,
    KnowledgeBatchResponseData,
    KnowledgeCurriculumInfo,
    KnowledgeDeleteResponseData,
    KnowledgeDetailResponseData,
    KnowledgeJobListResponseData,
    KnowledgeListItem,
    KnowledgeProcessRequest,
    KnowledgeProcessResponseData,
    KnowledgeReindexResponseData,
    KnowledgeSettingsResponseData,
    KnowledgeSourceInfo,
    KnowledgeStatisticsResponseData,
    KnowledgeUpdateRequest,
    KnowledgeUploadResponseData,
    KnowledgeVectorRemoveResponseData,
    VectorStatisticsResponseData,
)
from app.auth.models.enums import UserRole
from app.auth.schemas.user import User
from app.config.settings import Settings, get_settings
from app.core.rate_limit import import_limit, limiter, upload_limit
from app.knowledge.bulk_import import sources
from app.knowledge.bulk_import.exceptions import ImportSizeLimitExceededError
from app.knowledge.bulk_import.history.models import ImportJobRecord
from app.knowledge.bulk_import.history.repository import BaseImportJobRepository
from app.knowledge.bulk_import.service import JsonKnowledgeImportService
from app.knowledge.bulk_import.sources import ImportSourceItem, SourceEvent
from app.knowledge.repository.exceptions.exceptions import CKONotFoundError, CKOValidationError
from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.knowledge.repository.models.models import SearchFilter
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.schemas.enums import CKOStatus, EducationLevel, SubjectArea
from app.retrieval.embeddings.base import BaseEmbeddingProvider
from app.retrieval.services.retrieval_service import RetrievalService
from app.utils.logging import get_logger

logger = get_logger(__name__)

_require_content_manager = Depends(require_minimum_role(UserRole.TEACHER))
_require_super_admin = Depends(require_minimum_role(UserRole.SUPER_ADMINISTRATOR))

_ANALYTICS_WINDOW_DAYS = 30
_SORT_FIELDS = Literal["created_at", "updated_at", "display_title", "subject_area", "grade_or_year"]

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


def _to_list_item(cko: CanonicalKnowledgeObject) -> KnowledgeListItem:
    return KnowledgeListItem(
        cko_id=cko.cko_id,
        display_title=cko.display_title,
        subject_area=cko.subject.subject_area,
        education_level=cko.subject.education_level.level,
        grade_or_year=cko.subject.education_level.grade_or_year,
        topic_name=cko.topic.name,
        status=cko.status,
        tags=cko.metadata.tags,
        is_verified=cko.metadata.is_verified,
        curriculum_version_id=cko.metadata.curriculum_version_id,
        created_at=cko.metadata.created_at,
        updated_at=cko.metadata.updated_at,
    )


def _to_detail(cko: CanonicalKnowledgeObject, *, is_indexed: bool) -> KnowledgeDetailResponseData:
    return KnowledgeDetailResponseData(
        cko_id=cko.cko_id,
        display_title=cko.display_title,
        subject_area=cko.subject.subject_area,
        education_level=cko.subject.education_level.level,
        grade_or_year=cko.subject.education_level.grade_or_year,
        topic_name=cko.topic.name,
        status=cko.status,
        version=cko.metadata.version,
        tags=cko.metadata.tags,
        language=cko.metadata.language,
        is_verified=cko.metadata.is_verified,
        curriculum_version_id=cko.metadata.curriculum_version_id,
        created_at=cko.metadata.created_at,
        updated_at=cko.metadata.updated_at,
        curriculum=KnowledgeCurriculumInfo(
            curriculum_code=cko.curriculum.code,
            curriculum_name=cko.curriculum.name,
            curriculum_authority=cko.curriculum.authority,
            curriculum_year=cko.curriculum.year,
            topic_code=cko.topic.code,
            topic_name=cko.topic.name,
        ),
        source=KnowledgeSourceInfo(
            source=cko.metadata.source,
            source_page=cko.metadata.source_page,
            curriculum_code=cko.metadata.curriculum_code,
            created_by=cko.metadata.created_by,
        ),
        is_indexed=is_indexed,
        knowledge_content_block_count=len(cko.knowledge_content),
        assessment_item_count=len(cko.assessment_items),
    )


def _get_cko_or_404(repository: KnowledgeRepository, cko_id: str) -> CanonicalKnowledgeObject:
    cko = repository.get_by_id(cko_id)
    if cko is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"CKO '{cko_id}' not found.")
    return cko


def _directory_size_bytes(directory: Path | str) -> int | None:
    """
    Total size, in bytes, of every regular file under *directory*, or
    ``None`` if the directory doesn't exist or can't be walked — a
    best-effort disk-usage figure, never fatal to the endpoint reporting it.
    """
    path = Path(directory)
    if not path.exists():
        return None
    try:
        return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())
    except OSError:
        return None


def _last_n_days(n: int) -> list[str]:
    today = datetime.now(tz=UTC).date()
    return [(today - timedelta(days=offset)).isoformat() for offset in range(n - 1, -1, -1)]


def _daily_counts(timestamps: Iterable[datetime]) -> list[KnowledgeAnalyticsTimePoint]:
    counts = Counter(ts.astimezone(UTC).date().isoformat() for ts in timestamps)
    return [KnowledgeAnalyticsTimePoint(date=day, count=counts.get(day, 0)) for day in _last_n_days(_ANALYTICS_WINDOW_DAYS)]


def _daily_cumulative_counts(timestamps: Iterable[datetime]) -> list[KnowledgeAnalyticsTimePoint]:
    all_dates = sorted(ts.astimezone(UTC).date().isoformat() for ts in timestamps)
    window = _last_n_days(_ANALYTICS_WINDOW_DAYS)
    baseline = sum(1 for d in all_dates if d < window[0])
    counts = Counter(all_dates)
    points: list[KnowledgeAnalyticsTimePoint] = []
    running = baseline
    for day in window:
        running += counts.get(day, 0)
        points.append(KnowledgeAnalyticsTimePoint(date=day, count=running))
    return points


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


@router.post(
    "/import-json",
    response_model=SuccessResponse[ImportReportData],
    summary="Bulk-import already-generated CKO JSON knowledge objects",
    dependencies=[_require_super_admin],
)
@limiter.limit(import_limit)
async def import_json(
    request: Request,
    service: Annotated[JsonKnowledgeImportService, Depends(get_json_import_service)],
    import_job_repository: Annotated[BaseImportJobRepository, Depends(get_import_job_repository)],
    current_user: Annotated[User, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
    files: list[UploadFile] = File(...),
) -> SuccessResponse[ImportReportData]:
    """
    Bulk-import Canonical Knowledge Object JSON directly into the Knowledge
    Base and ChromaDB, bypassing the document-extraction pipeline entirely
    (these files are already structured CKOs, not raw documents).

    Accepts either one or more `.json` files (up to
    ``Settings.MAX_IMPORT_FILES_PER_REQUEST``), or a single `.zip` archive
    of `.json` files (bounded by its own size/entry-count limits — see
    ``app/knowledge/bulk_import/README.md``). For larger imports, use
    ``scripts/import_json_knowledge.py`` against a folder instead — this
    endpoint stays synchronous and is not intended for tens of thousands of
    files in one request.

    Unlike every other route in this router (``teacher``/``administrator``/
    ``super_administrator``), this one is ``super_administrator``-only —
    bulk-importing knowledge bypasses every quality/duplicate check the
    acquisition pipeline applies to uploaded documents, so it's reserved
    for the platform's most trusted role.

    Every run — successful or not — is persisted (see
    ``app.knowledge.bulk_import.history``) and retrievable afterwards via
    ``GET /knowledge/import-history``.
    """
    if len(files) == 1 and (files[0].filename or "").lower().endswith(".zip"):
        source_label = files[0].filename or "archive.zip"
    elif len(files) == 1:
        source_label = files[0].filename or "upload.json"
    else:
        source_label = f"{len(files)} files"

    events: Iterable[SourceEvent]
    if len(files) == 1 and (files[0].filename or "").lower().endswith(".zip"):
        zip_bytes = await files[0].read()
        events = sources.iter_zip(
            zip_bytes,
            max_uncompressed_total=settings.MAX_IMPORT_ZIP_UNCOMPRESSED_BYTES,
            max_uncompressed_per_file=settings.MAX_IMPORT_FILE_UNCOMPRESSED_BYTES,
            max_entries=settings.MAX_IMPORT_ZIP_ENTRY_COUNT,
        )
    else:
        if len(files) > settings.MAX_IMPORT_FILES_PER_REQUEST:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=(
                    f"{len(files)} files exceeds the per-request limit of "
                    f"{settings.MAX_IMPORT_FILES_PER_REQUEST}. For larger imports, run "
                    "scripts/import_json_knowledge.py against a folder instead."
                ),
            )
        non_json = [f.filename for f in files if not (f.filename or "").lower().endswith(".json")]
        if non_json:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Only .json files (or a single .zip archive) are accepted; got: {non_json}",
            )
        items: list[ImportSourceItem] = []
        for upload_file in files:
            content = await upload_file.read()
            items.append(ImportSourceItem(name=upload_file.filename or "upload.json", raw_bytes=content))
        events = items

    try:
        report = service.import_items(events)
    except ImportSizeLimitExceededError as exc:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=str(exc)) from exc

    import_job_repository.create(
        ImportJobRecord(source_label=source_label, created_by=current_user.email, report=report)
    )
    logger.info(
        "knowledge.import_json.persisted",
        source_label=source_label,
        imported_by=current_user.email,
        imported=report.imported,
        total_files=report.total_files,
    )

    return SuccessResponse(data=ImportReportData(**report.model_dump()))


@router.get(
    "/import-history",
    response_model=PaginationResponse[ImportJobRecordData],
    summary="List persisted bulk-import runs",
    dependencies=[_require_super_admin],
)
async def list_import_history(
    import_job_repository: Annotated[BaseImportJobRepository, Depends(get_import_job_repository)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> PaginationResponse[ImportJobRecordData]:
    """Every persisted ``POST /knowledge/import-json`` run, most recent first."""
    records = sorted(import_job_repository.list_all(), key=lambda record: record.created_at, reverse=True)
    total_items = len(records)
    total_pages = ceil(total_items / page_size) if total_items else 0
    start = (page - 1) * page_size
    page_items = records[start : start + page_size]
    return PaginationResponse(
        data=[ImportJobRecordData(**record.model_dump()) for record in page_items],
        pagination=PaginationMeta(page=page, page_size=page_size, total_items=total_items, total_pages=total_pages),
    )


@router.get(
    "/import-history/{id}",
    response_model=SuccessResponse[ImportJobRecordData],
    summary="Get one persisted bulk-import run",
    dependencies=[_require_super_admin],
)
async def get_import_history_item(
    id: str,
    import_job_repository: Annotated[BaseImportJobRepository, Depends(get_import_job_repository)],
) -> SuccessResponse[ImportJobRecordData]:
    """Fetch one persisted bulk-import run's full report by id."""
    record = import_job_repository.get_by_id(id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Import job '{id}' not found.")
    return SuccessResponse(data=ImportJobRecordData(**record.model_dump()))


@router.get(
    "/analytics",
    response_model=SuccessResponse[KnowledgeAnalyticsResponseData],
    summary="Knowledge base analytics",
    dependencies=[_require_super_admin],
)
async def analytics(
    repository: Annotated[KnowledgeRepository, Depends(get_knowledge_repository)],
    retrieval_service: Annotated[RetrievalService, Depends(get_retrieval_service)],
    import_job_repository: Annotated[BaseImportJobRepository, Depends(get_import_job_repository)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> SuccessResponse[KnowledgeAnalyticsResponseData]:
    """
    Subject/topic/grade/status distributions, 30-day growth and import
    activity, duplicate rate, embedding success rate, and repository disk
    usage — every figure computed from the Knowledge Repository, the vector
    store's live count, and persisted import history. ``average_retrieval_count``
    and ``average_confidence`` are always null — see the response schema.
    """
    ckos = repository.list()
    total = len(ckos)

    subjects: dict[str, int] = {}
    topics: dict[str, int] = {}
    grades: dict[str, int] = {}
    types: dict[str, int] = {}
    for cko in ckos:
        subjects[cko.subject.subject_area.value] = subjects.get(cko.subject.subject_area.value, 0) + 1
        topics[cko.topic.name] = topics.get(cko.topic.name, 0) + 1
        grades[cko.subject.education_level.grade_or_year] = grades.get(cko.subject.education_level.grade_or_year, 0) + 1
        types[cko.status.value] = types.get(cko.status.value, 0) + 1

    import_records = import_job_repository.list_all()
    total_import_files = sum(record.report.total_files for record in import_records)
    total_import_duplicates = sum(record.report.duplicates for record in import_records)
    duplicate_rate = (total_import_duplicates / total_import_files) if total_import_files else None

    try:
        indexed_count = retrieval_service.count()
        embedding_success_rate = (indexed_count / total) if total else None
    except Exception:  # deliberately tolerant — an unreachable vector store must not break analytics
        embedding_success_rate = None

    return SuccessResponse(
        data=KnowledgeAnalyticsResponseData(
            total_ckos=total,
            knowledge_growth=_daily_cumulative_counts(cko.metadata.created_at for cko in ckos),
            imports_per_day=_daily_counts(record.created_at for record in import_records),
            subjects_distribution=subjects,
            topics_distribution=topics,
            grades_distribution=grades,
            knowledge_types_distribution=types,
            duplicate_rate=duplicate_rate,
            embedding_success_rate=embedding_success_rate,
            repository_size_bytes=_directory_size_bytes(settings.KNOWLEDGE_REPOSITORY_DIRECTORY),
        )
    )


@router.get(
    "/settings",
    response_model=SuccessResponse[KnowledgeSettingsResponseData],
    summary="Live knowledge acquisition/import configuration",
    dependencies=[_require_super_admin],
)
async def knowledge_settings(
    settings: Annotated[Settings, Depends(get_settings)],
) -> SuccessResponse[KnowledgeSettingsResponseData]:
    """The live batch size, per-request/zip limits, duplicate-detection mode, and rate limits actually in effect."""
    return SuccessResponse(
        data=KnowledgeSettingsResponseData(
            import_embedding_batch_size=settings.IMPORT_EMBEDDING_BATCH_SIZE,
            max_import_files_per_request=settings.MAX_IMPORT_FILES_PER_REQUEST,
            max_import_zip_uncompressed_bytes=settings.MAX_IMPORT_ZIP_UNCOMPRESSED_BYTES,
            max_import_file_uncompressed_bytes=settings.MAX_IMPORT_FILE_UNCOMPRESSED_BYTES,
            max_import_zip_entry_count=settings.MAX_IMPORT_ZIP_ENTRY_COUNT,
            duplicate_detection_mode="exact_and_deep" if settings.IMPORT_DEEP_DUPLICATE_SCAN else "exact_only",
            rate_limit_upload=settings.RATE_LIMIT_UPLOAD,
            rate_limit_import=settings.RATE_LIMIT_IMPORT,
            rate_limit_default=settings.RATE_LIMIT_DEFAULT,
        )
    )


@router.get(
    "/vector/statistics",
    response_model=SuccessResponse[VectorStatisticsResponseData],
    summary="Vector store statistics",
    dependencies=[_require_super_admin],
)
async def vector_statistics(
    repository: Annotated[KnowledgeRepository, Depends(get_knowledge_repository)],
    retrieval_service: Annotated[RetrievalService, Depends(get_retrieval_service)],
    embedding_provider: Annotated[BaseEmbeddingProvider, Depends(get_embedding_provider)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> SuccessResponse[VectorStatisticsResponseData]:
    """Collection name, embedding model/dimensions, live vector count, disk usage, and reachability."""
    try:
        vector_count = retrieval_service.count()
        healthy = True
    except Exception:  # deliberately tolerant — this endpoint's job is to report health, not assume it
        vector_count = 0
        healthy = False

    return SuccessResponse(
        data=VectorStatisticsResponseData(
            collection_name=retrieval_service.collection_name,
            embedding_model=embedding_provider.model_name,
            dimensions=embedding_provider.dimensions,
            vector_count=vector_count,
            repository_count=repository.count(),
            disk_usage_bytes=_directory_size_bytes(settings.CHROMA_PERSIST_DIRECTORY),
            healthy=healthy,
        )
    )


@router.get(
    "",
    response_model=PaginationResponse[KnowledgeListItem],
    summary="List Canonical Knowledge Objects",
    dependencies=[_require_super_admin],
)
async def list_knowledge(
    repository: Annotated[KnowledgeRepository, Depends(get_knowledge_repository)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None, description="Case-insensitive substring match against title, topic name, and tags."),
    subject_area: SubjectArea | None = Query(default=None),
    topic_code: str | None = Query(default=None),
    grade_or_year: str | None = Query(default=None),
    education_level: EducationLevel | None = Query(default=None),
    curriculum_version_id: str | None = Query(default=None),
    knowledge_type: CKOStatus | None = Query(
        default=None,
        description="Filters by CKOStatus (draft/under_review/approved/published/deprecated) — the closest concept to a 'knowledge type' this schema has.",
    ),
    sort_by: _SORT_FIELDS = Query(default="created_at"),
    sort_order: Literal["asc", "desc"] = Query(default="desc"),
) -> PaginationResponse[KnowledgeListItem]:
    """List CKOs: paginated, filtered by curriculum placement/status, free-text searched, and sorted."""
    ckos = repository.search(
        SearchFilter(
            subject_area=subject_area,
            education_level=education_level,
            grade_or_year=grade_or_year,
            topic_code=topic_code,
            curriculum_version_id=curriculum_version_id,
        )
    )

    if knowledge_type is not None:
        ckos = [cko for cko in ckos if cko.status == knowledge_type]

    if search:
        needle = search.strip().lower()
        ckos = [
            cko
            for cko in ckos
            if needle in cko.display_title.lower()
            or needle in cko.topic.name.lower()
            or any(needle in tag for tag in cko.metadata.tags)
        ]

    sort_key_fns = {
        "created_at": lambda cko: cko.metadata.created_at,
        "updated_at": lambda cko: cko.metadata.updated_at,
        "display_title": lambda cko: cko.display_title.lower(),
        "subject_area": lambda cko: cko.subject.subject_area.value,
        "grade_or_year": lambda cko: cko.subject.education_level.grade_or_year,
    }
    ckos.sort(key=sort_key_fns[sort_by], reverse=(sort_order == "desc"))

    total_items = len(ckos)
    total_pages = ceil(total_items / page_size) if total_items else 0
    start = (page - 1) * page_size
    page_items = ckos[start : start + page_size]

    return PaginationResponse(
        data=[_to_list_item(cko) for cko in page_items],
        pagination=PaginationMeta(page=page, page_size=page_size, total_items=total_items, total_pages=total_pages),
    )


@router.get(
    "/{id}",
    response_model=SuccessResponse[KnowledgeDetailResponseData],
    summary="Get a single Canonical Knowledge Object",
    dependencies=[_require_super_admin],
)
async def get_knowledge(
    id: str,
    repository: Annotated[KnowledgeRepository, Depends(get_knowledge_repository)],
    retrieval_service: Annotated[RetrievalService, Depends(get_retrieval_service)],
) -> SuccessResponse[KnowledgeDetailResponseData]:
    """One CKO's full detail view: metadata, curriculum information, embedding/index status, and source information."""
    cko = _get_cko_or_404(repository, id)
    return SuccessResponse(data=_to_detail(cko, is_indexed=retrieval_service.is_indexed(id)))


@router.patch(
    "/{id}",
    response_model=SuccessResponse[KnowledgeDetailResponseData],
    summary="Update a CKO's metadata",
    dependencies=[_require_super_admin],
)
async def update_knowledge(
    id: str,
    body: KnowledgeUpdateRequest,
    repository: Annotated[KnowledgeRepository, Depends(get_knowledge_repository)],
    retrieval_service: Annotated[RetrievalService, Depends(get_retrieval_service)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> SuccessResponse[KnowledgeDetailResponseData]:
    """
    Update metadata fields only (tags, verification, source, curriculum
    code, language, status) — never ``knowledge_content``, ``assessment_items``,
    ``subject``, ``topic``, or ``curriculum``, and never the vector store. Use
    ``POST /knowledge/{id}/reindex`` explicitly if a change should also
    refresh this CKO's embedding.
    """
    cko = _get_cko_or_404(repository, id)

    # Only explicitly-non-null fields are applied — every metadata field
    # this route can touch (tags, is_verified, source, source_page,
    # curriculum_code, language) is non-optional on CKOMetadata itself
    # except source/source_page, so a bare "not None" check (rather than
    # ``exclude_unset``) is both simpler and avoids ever handing
    # ``model_copy`` a null for a field CKOMetadata's own type doesn't
    # allow — ``model_copy(update=...)`` does not validate.
    metadata_updates: dict[str, object] = {}
    if body.tags is not None:
        metadata_updates["tags"] = body.tags
    if body.is_verified is not None:
        metadata_updates["is_verified"] = body.is_verified
    if body.source is not None:
        metadata_updates["source"] = body.source
    if body.source_page is not None:
        metadata_updates["source_page"] = body.source_page
    if body.curriculum_code is not None:
        metadata_updates["curriculum_code"] = body.curriculum_code
    if body.language is not None:
        metadata_updates["language"] = body.language

    if metadata_updates:
        metadata_updates["updated_at"] = datetime.now(tz=UTC)
        cko.metadata = cko.metadata.model_copy(update=metadata_updates)
    if body.status is not None:
        cko.status = body.status
    if not metadata_updates and body.status is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields provided to update.")

    try:
        repository.update(cko)
    except CKONotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except CKOValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="\n".join(exc.errors)) from exc

    logger.info(
        "knowledge.updated",
        cko_id=id,
        updated_by=current_user.email,
        fields=list(metadata_updates.keys()) + (["status"] if body.status is not None else []),
    )
    return SuccessResponse(data=_to_detail(cko, is_indexed=retrieval_service.is_indexed(id)))


@router.delete(
    "/{id}",
    response_model=SuccessResponse[KnowledgeDeleteResponseData],
    summary="Delete a Canonical Knowledge Object",
    dependencies=[_require_super_admin],
)
async def delete_knowledge(
    id: str,
    repository: Annotated[KnowledgeRepository, Depends(get_knowledge_repository)],
    retrieval_service: Annotated[RetrievalService, Depends(get_retrieval_service)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> SuccessResponse[KnowledgeDeleteResponseData]:
    """Delete a CKO from the Knowledge Repository and remove its vector, if any. Audited via structured logging."""
    if not repository.exists(id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"CKO '{id}' not found.")

    was_indexed = retrieval_service.is_indexed(id)
    retrieval_service.remove_cko(id)
    deleted = repository.delete(id)

    logger.info("knowledge.deleted", cko_id=id, deleted_by=current_user.email, was_indexed=was_indexed)
    return SuccessResponse(
        data=KnowledgeDeleteResponseData(cko_id=id, deleted_from_repository=deleted, deleted_from_vector_store=was_indexed)
    )


@router.post(
    "/{id}/reindex",
    response_model=SuccessResponse[KnowledgeReindexResponseData],
    summary="Rebuild a CKO's embedding and vector entry",
    dependencies=[_require_super_admin],
)
async def reindex_knowledge(
    id: str,
    repository: Annotated[KnowledgeRepository, Depends(get_knowledge_repository)],
    retrieval_service: Annotated[RetrievalService, Depends(get_retrieval_service)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> SuccessResponse[KnowledgeReindexResponseData]:
    """Re-embed this CKO from its current content and overwrite (or create) its vector entry."""
    cko = _get_cko_or_404(repository, id)

    if retrieval_service.is_indexed(id):
        retrieval_service.reindex_cko(cko)
        result_status = "reindexed"
    else:
        retrieval_service.index_cko(cko)
        result_status = "indexed"

    logger.info("knowledge.reindexed", cko_id=id, reindexed_by=current_user.email, status=result_status)
    return SuccessResponse(data=KnowledgeReindexResponseData(cko_id=id, status=result_status))


@router.delete(
    "/{id}/vector",
    response_model=SuccessResponse[KnowledgeVectorRemoveResponseData],
    summary="Remove a CKO's vector entry only",
    dependencies=[_require_super_admin],
)
async def remove_knowledge_vector(
    id: str,
    repository: Annotated[KnowledgeRepository, Depends(get_knowledge_repository)],
    retrieval_service: Annotated[RetrievalService, Depends(get_retrieval_service)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> SuccessResponse[KnowledgeVectorRemoveResponseData]:
    """Remove this CKO's vector from the index; the Knowledge Repository entry is left untouched."""
    if not repository.exists(id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"CKO '{id}' not found.")

    was_indexed = retrieval_service.is_indexed(id)
    retrieval_service.remove_cko(id)

    logger.info("knowledge.vector_removed", cko_id=id, removed_by=current_user.email)
    return SuccessResponse(data=KnowledgeVectorRemoveResponseData(cko_id=id, removed_from_vector_store=was_indexed))
