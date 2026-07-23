"""
AcquisitionStatisticsBuilder — aggregates ``AcquisitionJob`` history into
the admin-facing statistics ``GET /knowledge/statistics`` reports:
documents processed, CKOs generated, subjects/classes detected,
duplicates found, quality score distribution, embedding status, and
failed documents.

Reuses existing report builders rather than recomputing their logic —
``QualityReportBuilder`` for the quality-score distribution,
``DuplicateReportBuilder`` for file-checksum duplicate groups. CKO-level
near-duplicate findings are recovered from ``AcquisitionJob.warnings``
(recorded by ``AcquisitionProcessor._check_cko_duplicates``) rather than
tracked in a second place.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.acquisition.models.lifecycle import LifecycleState
from app.acquisition.models.models import AcquisitionJob
from app.acquisition.reports.duplicates import DuplicateReportBuilder
from app.quality.reports.summary import QualityReportBuilder, QualitySummaryReport

_NEAR_DUPLICATE_MARKER = "near-duplicate"

# A CKO counts as "embedded" once its job has passed through EMBEDDED —
# including PUBLISHED/ARCHIVED, both of which are only reachable via EMBEDDED.
_EMBEDDED_OR_LATER_STATES: frozenset[LifecycleState] = frozenset(
    {LifecycleState.EMBEDDED, LifecycleState.PUBLISHED, LifecycleState.ARCHIVED}
)


class FailedDocumentSummary(BaseModel):
    """One failed job's identity and why it failed, for the admin report."""

    model_config = {"frozen": True}

    job_id: str
    filename: str
    status: str
    errors: list[str] = Field(default_factory=list)


class AcquisitionStatistics(BaseModel):
    """Aggregate statistics across every job ever ingested."""

    model_config = {"frozen": True}

    documents_processed: int = Field(default=0, ge=0)
    ckos_generated: int = Field(default=0, ge=0)
    subjects_detected: dict[str, int] = Field(default_factory=dict)
    classes_detected: dict[str, int] = Field(default_factory=dict)
    exact_duplicate_file_groups: int = Field(default=0, ge=0)
    near_duplicate_ckos_flagged: int = Field(default=0, ge=0)
    quality_distribution: QualitySummaryReport = Field(default_factory=QualitySummaryReport)
    embedded_count: int = Field(default=0, ge=0)
    not_yet_embedded_count: int = Field(default=0, ge=0)
    failed_documents: list[FailedDocumentSummary] = Field(default_factory=list)


class AcquisitionStatisticsBuilder:
    """Builds an ``AcquisitionStatistics`` snapshot from every known ``AcquisitionJob``."""

    def __init__(
        self,
        quality_report_builder: QualityReportBuilder | None = None,
        duplicate_report_builder: DuplicateReportBuilder | None = None,
    ) -> None:
        self._quality_reports = quality_report_builder or QualityReportBuilder()
        self._duplicate_reports = duplicate_report_builder or DuplicateReportBuilder()

    def build(self, jobs: list[AcquisitionJob]) -> AcquisitionStatistics:
        subjects: dict[str, int] = {}
        classes: dict[str, int] = {}
        ckos_generated = 0
        embedded_count = 0
        near_duplicates = 0
        failed_documents: list[FailedDocumentSummary] = []
        quality_scores = []

        for job in jobs:
            for cko in job.generated_ckos:
                ckos_generated += 1
                subject_key = cko.subject.subject_area.value
                subjects[subject_key] = subjects.get(subject_key, 0) + 1
                class_key = cko.subject.education_level.grade_or_year
                classes[class_key] = classes.get(class_key, 0) + 1

            if job.status in _EMBEDDED_OR_LATER_STATES:
                embedded_count += len(job.generated_ckos)

            near_duplicates += sum(1 for warning in job.warnings if _NEAR_DUPLICATE_MARKER in warning)

            if job.quality_score is not None:
                quality_scores.append(job.quality_score)

            if job.is_failed:
                failed_documents.append(
                    FailedDocumentSummary(
                        job_id=job.job_id,
                        filename=job.upload.original_filename,
                        status=job.status.value,
                        errors=job.errors,
                    )
                )

        duplicate_report = self._duplicate_reports.build(jobs)

        return AcquisitionStatistics(
            documents_processed=len(jobs),
            ckos_generated=ckos_generated,
            subjects_detected=subjects,
            classes_detected=classes,
            exact_duplicate_file_groups=len(duplicate_report.groups),
            near_duplicate_ckos_flagged=near_duplicates,
            quality_distribution=self._quality_reports.build(quality_scores),
            embedded_count=embedded_count,
            not_yet_embedded_count=ckos_generated - embedded_count,
            failed_documents=failed_documents,
        )
