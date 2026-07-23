"""
Request/response schemas for the v1 knowledge endpoints:
POST /knowledge/upload, POST /knowledge/process, POST /knowledge/batch,
GET /knowledge/jobs, GET /knowledge/jobs/{id}, POST /knowledge/jobs/{id}/retry,
GET /knowledge/statistics, GET /knowledge, GET /knowledge/{id}.

Upload/process/jobs/statistics routes are real — backed by
``app.acquisition.AcquisitionService`` (see ``app/api/v1/knowledge/routes.py``
and ``app/api/dependencies/acquisition.py``). ``GET /knowledge`` and
``GET /knowledge/{id}`` (listing/reading published CKOs directly) remain
contract-only stubs, out of scope for the acquisition-pipeline milestone
that implemented everything else in this module.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.acquisition.reports.statistics import AcquisitionStatistics
from app.knowledge.schemas.enums import EducationLevel, SubjectArea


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


class KnowledgeListItem(BaseModel):
    """One row in a paginated CKO listing."""

    cko_id: str
    display_title: str
    subject_area: SubjectArea
    education_level: EducationLevel
    grade_or_year: str


class KnowledgeDetailResponseData(BaseModel):
    """A single CKO's detail view."""

    cko_id: str
    display_title: str
    subject_area: SubjectArea
    education_level: EducationLevel
    grade_or_year: str
    topic_name: str
    curriculum_version_id: str | None = Field(default=None)
