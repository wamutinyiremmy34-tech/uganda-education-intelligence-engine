"""
AcquisitionService — the Knowledge Acquisition Platform's public facade:
single file, multiple files, and folder ingestion; job status; batch
progress reporting; duplicate reporting.

Delegates the actual per-document pipeline to an injected
``AcquisitionProcessor``. Batch ingestion drives an injected
``BaseJobQueue`` — every path is enqueued first, then drained
synchronously; a future milestone could swap in an async worker pulling
from the same queue without changing this class (see the package README).
"""

from __future__ import annotations

from pathlib import Path

from app.acquisition.jobs.exceptions import JobNotFoundError
from app.acquisition.jobs.repository import BaseJobRepository
from app.acquisition.models.lifecycle import LifecycleState
from app.acquisition.models.models import AcquisitionJob, BatchJob, BatchProgress
from app.acquisition.processing.processor import AcquisitionProcessor
from app.acquisition.queue.job_queue import BaseJobQueue, InMemoryJobQueue
from app.acquisition.reports.duplicates import DuplicateReport, DuplicateReportBuilder
from app.acquisition.reports.progress import BatchProgressReportBuilder
from app.acquisition.reports.statistics import AcquisitionStatistics, AcquisitionStatisticsBuilder


class AcquisitionService:
    def __init__(
        self,
        processor: AcquisitionProcessor | None = None,
        job_queue: BaseJobQueue | None = None,
        progress_report_builder: BatchProgressReportBuilder | None = None,
        duplicate_report_builder: DuplicateReportBuilder | None = None,
        statistics_builder: AcquisitionStatisticsBuilder | None = None,
    ) -> None:
        self._processor = processor or AcquisitionProcessor()
        self._queue = job_queue or InMemoryJobQueue()
        self._progress_reports = progress_report_builder or BatchProgressReportBuilder()
        self._duplicate_reports = duplicate_report_builder or DuplicateReportBuilder()
        self._statistics = statistics_builder or AcquisitionStatisticsBuilder()

    @property
    def job_repository(self) -> BaseJobRepository:
        return self._processor.job_repository

    # ── Ingestion ──────────────────────────────────────────────────────────

    def ingest_file(self, path: Path | str) -> AcquisitionJob:
        """Ingest a single file, synchronously, outside of any batch."""
        return self._processor.process(Path(path))

    def ingest_files(self, paths: list[Path | str]) -> BatchJob:
        """Ingest multiple files as one batch, via the job queue."""
        batch = BatchJob()
        for path in paths:
            self._queue.enqueue(str(path))

        job_ids: list[str] = []
        while not self._queue.is_empty():
            queued_path = self._queue.dequeue()
            if queued_path is None:
                break
            job = self._processor.process(queued_path, batch_id=batch.batch_id)
            job_ids.append(job.job_id)

        return batch.model_copy(update={"job_ids": job_ids})

    def ingest_folder(self, folder: Path | str, *, pattern: str = "*") -> BatchJob:
        """Ingest every file directly within *folder* matching *pattern*, as one batch."""
        folder_path = Path(folder)
        files = sorted(p for p in folder_path.glob(pattern) if p.is_file())
        return self.ingest_files(list(files))

    # ── Fully automatic ingestion (no human review gate) ────────────────────
    #
    # ``ingest_file``/``ingest_files``/``ingest_folder`` above stop at
    # PENDING_REVIEW by design (see the package README's Human Review
    # section) — a person decides whether to approve. The ``_auto`` variants
    # below are additive: they call the exact same ingestion methods, then
    # auto-approve and auto-embed any job whose quality gate passed,
    # reusing ``approve_job``/``mark_embedded`` verbatim. Jobs that fail
    # outright, or pass GENERATED but fail the quality gate, are left at
    # whatever state they reached for a human to review — auto-publishing
    # never overrides a failing quality score.

    def ingest_file_auto(self, path: Path | str) -> AcquisitionJob:
        """Ingest one file and, if it passes quality review, approve + embed it automatically."""
        return self._auto_advance(self.ingest_file(path))

    def ingest_files_auto(self, paths: list[Path | str]) -> BatchJob:
        """Ingest multiple files and auto-advance every job that passes quality review."""
        batch = self.ingest_files(paths)
        for job in self.get_batch_jobs(batch.batch_id):
            self._auto_advance(job)
        return batch

    def ingest_folder_auto(self, folder: Path | str, *, pattern: str = "*") -> BatchJob:
        """Ingest a folder and auto-advance every job that passes quality review."""
        batch = self.ingest_folder(folder, pattern=pattern)
        for job in self.get_batch_jobs(batch.batch_id):
            self._auto_advance(job)
        return batch

    def _auto_advance(self, job: AcquisitionJob) -> AcquisitionJob:
        """Approve + embed *job* if it reached PENDING_REVIEW with a passing quality score; otherwise leave it as-is."""
        if job.status != LifecycleState.PENDING_REVIEW:
            return job
        if job.quality_score is None or not job.quality_score.passed:
            return job
        self.approve_job(job.job_id)
        return self.mark_embedded(job.job_id)

    # ── Status / progress ──────────────────────────────────────────────────

    def get_job(self, job_id: str) -> AcquisitionJob | None:
        return self._processor.job_repository.get_by_id(job_id)

    def get_batch_jobs(self, batch_id: str) -> list[AcquisitionJob]:
        return self._processor.job_repository.list_by_batch(batch_id)

    def get_batch_progress(self, batch_id: str) -> BatchProgress:
        jobs = self.get_batch_jobs(batch_id)
        return self._progress_reports.build(batch_id, jobs)

    def get_duplicate_report(self) -> DuplicateReport:
        """A duplicate report across every job ever ingested through this service."""
        return self._duplicate_reports.build(self._processor.job_repository.list_all())

    def get_statistics(self) -> AcquisitionStatistics:
        """Aggregate statistics across every job ever ingested through this service."""
        return self._statistics.build(self._processor.job_repository.list_all())

    def retry_job(self, job_id: str) -> AcquisitionJob:
        """
        Re-run a failed job's original upload through the pipeline as a
        brand-new job (a new ``job_id`` — the failed job itself is
        immutable history, never rewritten in place).

        Raises:
            JobNotFoundError: If *job_id* does not exist.
            ValueError: If the job did not fail (nothing to retry).
        """
        original = self.get_job(job_id)
        if original is None:
            raise JobNotFoundError(job_id)
        if not original.is_failed:
            raise ValueError(f"Job '{job_id}' has not failed (status='{original.status.value}') — nothing to retry.")
        return self._processor.process(original.upload.stored_path, batch_id=original.batch_id)

    # ── Human review / post-approval lifecycle ────────────────────────────

    def approve_job(self, job_id: str, *, reviewer_id: str | None = None, notes: str | None = None) -> AcquisitionJob:
        return self._processor.approve(job_id, reviewer_id=reviewer_id, notes=notes)

    def reject_job(self, job_id: str, *, reviewer_id: str | None = None, notes: str | None = None) -> AcquisitionJob:
        return self._processor.reject(job_id, reviewer_id=reviewer_id, notes=notes)

    def request_changes(self, job_id: str, *, reviewer_id: str | None = None, notes: str | None = None) -> AcquisitionJob:
        return self._processor.request_changes(job_id, reviewer_id=reviewer_id, notes=notes)

    def mark_embedded(self, job_id: str) -> AcquisitionJob:
        return self._processor.mark_embedded(job_id)

    def publish(self, job_id: str) -> AcquisitionJob:
        return self._processor.publish(job_id)

    def archive(self, job_id: str) -> AcquisitionJob:
        return self._processor.archive(job_id)
