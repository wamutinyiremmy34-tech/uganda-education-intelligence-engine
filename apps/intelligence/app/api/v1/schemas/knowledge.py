"""
Request/response schemas for the v1 knowledge endpoints:
POST /knowledge/upload, POST /knowledge/process, POST /knowledge/batch,
GET /knowledge/jobs, GET /knowledge/jobs/{id}, POST /knowledge/jobs/{id}/retry,
GET /knowledge/statistics, POST /knowledge/import-json, GET /knowledge,
GET /knowledge/{id}, PATCH /knowledge/{id}, DELETE /knowledge/{id},
POST /knowledge/{id}/reindex, DELETE /knowledge/{id}/vector,
GET /knowledge/vector/statistics, GET /knowledge/import-history,
GET /knowledge/import-history/{id}, GET /knowledge/analytics,
GET /knowledge/settings.

Every route in this module is now real — backed by
``app.acquisition.AcquisitionService`` (upload/process/batch/jobs/statistics),
``app.knowledge.bulk_import.JsonKnowledgeImportService`` (import-json), the
``KnowledgeRepository``/``RetrievalService`` pair directly (the CKO
list/detail/update/delete/reindex/vector-statistics group), and
``app.knowledge.bulk_import.history`` (persisted import run history). See
``app/api/v1/knowledge/routes.py`` and ``app/api/dependencies/`` for the
wiring of each.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.acquisition.reports.statistics import AcquisitionStatistics
from app.knowledge.bulk_import.history.models import ImportJobRecord
from app.knowledge.bulk_import.models import ImportReport
from app.knowledge.schemas.enums import CKOStatus, EducationLevel, SubjectArea


class KnowledgeUploadResponseData(BaseModel):
    """What accepting an uploaded source document returns — ``document_id`` is passed to ``/knowledge/process``."""

    document_id: str
    filename: str
    status: str = Field(default="received")


class KnowledgeProcessRequest(BaseModel):
    """Request to run the curriculum pipeline + CKO generator over a previously uploaded document."""

    document_id: str = Field(..., min_length=1)


class KnowledgeProcessResponseData(BaseModel):
    """
    What a completed processing run returns.

    ``quality_score``/``quality_passed``/``warnings`` are populated once the
    document reaches quality scoring, even if it fails to reach
    PENDING_REVIEW; ``cko_ids`` is empty until CKOs are actually generated.
    """

    document_id: str
    status: str = Field(default="queued")
    cko_ids: list[str] = Field(default_factory=list)
    quality_score: float | None = Field(default=None, ge=0.0, le=100.0)
    quality_passed: bool | None = Field(default=None)
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


class KnowledgeBatchRequest(BaseModel):
    """Request to process several previously uploaded documents together as one batch."""

    document_ids: list[str] = Field(..., min_length=1)


class KnowledgeBatchResponseData(BaseModel):
    """What kicking off a batch of document processing returns."""

    batch_id: str
    job_ids: list[str] = Field(default_factory=list)


class AcquisitionJobData(BaseModel):
    """
    A slim, API-safe view of an ``AcquisitionJob`` — deliberately omits
    ``UploadedDocument.stored_path`` (a server filesystem path) and full
    ``CanonicalKnowledgeObject`` bodies (only their ids), matching the
    principle that internal storage details never cross the API boundary.
    """

    job_id: str
    batch_id: str | None
    status: str
    filename: str
    detected_format: str | None
    cko_ids: list[str]
    quality_score: float | None = Field(default=None, ge=0.0, le=100.0)
    quality_passed: bool | None = Field(default=None)
    errors: list[str]
    warnings: list[str]
    created_at: datetime
    updated_at: datetime


class KnowledgeJobListResponseData(BaseModel):
    """A page of acquisition jobs, most recently created first."""

    jobs: list[AcquisitionJobData] = Field(default_factory=list)
    total: int = Field(default=0, ge=0)


class KnowledgeStatisticsResponseData(AcquisitionStatistics):
    """
    Admin-facing aggregate statistics for GET /knowledge/statistics.

    Identical in shape to ``AcquisitionStatistics`` (see
    ``app.acquisition.reports.statistics``) — subclassed rather than
    aliased only so this module's schemas are all independently
    discoverable/importable from one place, per this package's convention.
    """


class ImportReportData(ImportReport):
    """
    Response body for ``POST /knowledge/import-json`` — identical in shape
    to ``bulk_import.models.ImportReport`` (already API-shaped: no
    acquisition-pipeline coupling to strip, unlike
    ``KnowledgeStatisticsResponseData``). Subclassed rather than aliased
    only so this module's schemas are all independently discoverable/
    importable from one place, per this package's convention.
    """


class KnowledgeListItem(BaseModel):
    """One row in a paginated CKO listing."""

    cko_id: str
    display_title: str
    subject_area: SubjectArea
    education_level: EducationLevel
    grade_or_year: str
    topic_name: str
    status: CKOStatus
    tags: list[str] = Field(default_factory=list)
    is_verified: bool
    curriculum_version_id: str | None = Field(default=None)
    created_at: datetime
    updated_at: datetime


class KnowledgeCurriculumInfo(BaseModel):
    """Curriculum placement, echoed on the CKO detail view."""

    curriculum_code: str
    curriculum_name: str
    curriculum_authority: str
    curriculum_year: int
    topic_code: str
    topic_name: str


class KnowledgeSourceInfo(BaseModel):
    """Provenance of a CKO, echoed on the detail view."""

    source: str | None = Field(default=None, description="Source document title or URL.")
    source_page: str | None = Field(default=None)
    curriculum_code: str | None = Field(default=None, description="NCDC curriculum code, if assigned.")
    created_by: str


class KnowledgeDetailResponseData(BaseModel):
    """A single CKO's detail view: metadata, curriculum information, embedding/index status, and source information."""

    cko_id: str
    display_title: str
    subject_area: SubjectArea
    education_level: EducationLevel
    grade_or_year: str
    topic_name: str
    status: CKOStatus
    version: str
    tags: list[str] = Field(default_factory=list)
    language: str
    is_verified: bool
    curriculum_version_id: str | None = Field(default=None)
    created_at: datetime
    updated_at: datetime
    curriculum: KnowledgeCurriculumInfo
    source: KnowledgeSourceInfo
    is_indexed: bool = Field(
        description=(
            "Whether this CKO currently has a vector in the retrieval index. "
            "Embedding and indexing happen as one atomic step in this "
            "platform (see RetrievalService.index_cko), so 'embedded' and "
            "'indexed' are the same underlying fact, not two independent "
            "states."
        )
    )
    knowledge_content_block_count: int = Field(ge=0)
    assessment_item_count: int = Field(ge=0)


class KnowledgeUpdateRequest(BaseModel):
    """
    PATCH /knowledge/{id} — metadata-only update.

    Every field is optional; only fields explicitly set are applied. Never
    touches ``knowledge_content``/``assessment_items``/``subject``/``topic``/
    ``curriculum`` (a content or curriculum-placement change would require
    re-embedding, which this route deliberately never does — use
    ``POST /knowledge/{id}/reindex`` explicitly for that) and never touches
    the vector store.
    """

    tags: list[str] | None = Field(default=None)
    is_verified: bool | None = Field(default=None)
    source: str | None = Field(default=None)
    source_page: str | None = Field(default=None)
    curriculum_code: str | None = Field(default=None)
    language: str | None = Field(default=None)
    status: CKOStatus | None = Field(default=None)


class KnowledgeDeleteResponseData(BaseModel):
    """Confirmation body for DELETE /knowledge/{id}."""

    cko_id: str
    deleted_from_repository: bool
    deleted_from_vector_store: bool


class KnowledgeReindexResponseData(BaseModel):
    """Confirmation body for POST /knowledge/{id}/reindex."""

    cko_id: str
    status: str = Field(description="'indexed' (first time) or 'reindexed' (already had a vector).")


class KnowledgeVectorRemoveResponseData(BaseModel):
    """Confirmation body for DELETE /knowledge/{id}/vector."""

    cko_id: str
    removed_from_vector_store: bool


class VectorStatisticsResponseData(BaseModel):
    """Response body for GET /knowledge/vector/statistics."""

    collection_name: str
    embedding_model: str
    dimensions: int
    vector_count: int
    repository_count: int
    disk_usage_bytes: int | None = Field(
        default=None, description="Size of the persist directory on disk, or null if it could not be measured."
    )
    healthy: bool
    last_indexed_at: None = Field(
        default=None,
        description="Not tracked by this vector store backend — Chroma records no per-collection last-write timestamp.",
    )


class ImportJobRecordData(ImportJobRecord):
    """
    One persisted bulk-import run — response shape for
    GET /knowledge/import-history and GET /knowledge/import-history/{id}.
    Subclassed rather than aliased only so this module's schemas are all
    independently discoverable/importable from one place, per this
    package's convention.
    """


class KnowledgeAnalyticsTimePoint(BaseModel):
    """One day's worth of an analytics time series."""

    date: str = Field(description="ISO 8601 date, e.g. '2026-08-07'.")
    count: int = Field(ge=0)


class KnowledgeAnalyticsResponseData(BaseModel):
    """
    Response body for GET /knowledge/analytics.

    Every field is computed from real, currently-stored data (the Knowledge
    Repository, the vector store's count, and persisted import-job history)
    — nothing here is a placeholder. ``average_retrieval_count`` and
    ``average_confidence`` are the two exceptions: this platform does not
    log individual retrieval events (which CKOs were returned, at what
    score, how often), so those two fields are always ``null`` rather than
    a fabricated number — see their descriptions.
    """

    total_ckos: int = Field(ge=0)
    knowledge_growth: list[KnowledgeAnalyticsTimePoint] = Field(
        default_factory=list, description="Cumulative CKO count by day, over the last 30 days, from CKOMetadata.created_at."
    )
    imports_per_day: list[KnowledgeAnalyticsTimePoint] = Field(
        default_factory=list, description="Count of bulk-import runs by day, over the last 30 days, from persisted import history."
    )
    subjects_distribution: dict[str, int] = Field(default_factory=dict)
    topics_distribution: dict[str, int] = Field(default_factory=dict)
    grades_distribution: dict[str, int] = Field(default_factory=dict)
    knowledge_types_distribution: dict[str, int] = Field(
        default_factory=dict,
        description="Grouped by CKOStatus — the closest concept to a 'knowledge type' taxonomy this schema has.",
    )
    duplicate_rate: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="duplicates / total_files across every persisted bulk-import run, or null if no runs exist yet.",
    )
    embedding_success_rate: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="indexed vector count / stored CKO count, or null if the repository is empty.",
    )
    repository_size_bytes: int | None = Field(
        default=None, description="Size of the Knowledge Repository's storage directory on disk, or null if it could not be measured."
    )
    average_retrieval_count: None = Field(
        default=None, description="Not tracked — no retrieval-event log exists in this platform."
    )
    average_confidence: None = Field(
        default=None, description="Not tracked — retrieval scores are not persisted per-query in this platform."
    )


class KnowledgeSettingsResponseData(BaseModel):
    """
    Response body for GET /knowledge/settings — the live, currently-active
    configuration governing knowledge acquisition/import, read directly
    from ``Settings`` (not a separate, potentially-stale copy).
    """

    import_embedding_batch_size: int
    max_import_files_per_request: int
    max_import_zip_uncompressed_bytes: int
    max_import_file_uncompressed_bytes: int
    max_import_zip_entry_count: int
    duplicate_detection_mode: str = Field(
        description="'exact_and_deep' when whole-repository content-hash scanning is enabled, else 'exact_only' (id + in-batch content-hash checks only)."
    )
    rate_limit_upload: str
    rate_limit_import: str
    rate_limit_default: str
    auto_embedding_enabled: bool = Field(
        default=True,
        description="Always true — every ingestion path in this platform embeds automatically; there is no deferred/manual embedding mode.",
    )
    auto_indexing_enabled: bool = Field(
        default=True,
        description="Always true — embedding and vector indexing happen as one atomic step; there is no separate manual indexing step.",
    )
