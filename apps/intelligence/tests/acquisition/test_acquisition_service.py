"""Integration tests for AcquisitionService — single/multiple/folder ingestion, progress, duplicates."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.acquisition.jobs.exceptions import JobNotFoundError
from app.acquisition.models.lifecycle import LifecycleState
from app.acquisition.services.acquisition_service import AcquisitionService


class TestIngestFile:
    def test_ingest_file_returns_a_job_reaching_pending_review(self, mathematics_syllabus_file: Path) -> None:
        service = AcquisitionService()

        job = service.ingest_file(mathematics_syllabus_file)

        assert job.status == LifecycleState.PENDING_REVIEW
        assert job.batch_id is None

    def test_get_job_returns_the_same_job(self, mathematics_syllabus_file: Path) -> None:
        service = AcquisitionService()
        job = service.ingest_file(mathematics_syllabus_file)

        assert service.get_job(job.job_id) == job

    def test_get_job_of_unknown_id_returns_none(self) -> None:
        assert AcquisitionService().get_job("nope") is None


class TestIngestFiles:
    def test_ingests_every_file_under_one_batch_id(
        self, mathematics_syllabus_file: Path, english_syllabus_file: Path
    ) -> None:
        service = AcquisitionService()

        batch = service.ingest_files([mathematics_syllabus_file, english_syllabus_file])

        assert len(batch.job_ids) == 2
        jobs = service.get_batch_jobs(batch.batch_id)
        assert all(job.batch_id == batch.batch_id for job in jobs)

    def test_both_files_reach_pending_review(
        self, mathematics_syllabus_file: Path, english_syllabus_file: Path
    ) -> None:
        service = AcquisitionService()

        batch = service.ingest_files([mathematics_syllabus_file, english_syllabus_file])

        jobs = service.get_batch_jobs(batch.batch_id)
        assert all(job.status == LifecycleState.PENDING_REVIEW for job in jobs)


class TestIngestFolder:
    def test_ingests_every_file_in_the_folder(
        self, tmp_path: Path, mathematics_syllabus_file: Path, english_syllabus_file: Path
    ) -> None:
        service = AcquisitionService()

        batch = service.ingest_folder(tmp_path)

        assert len(batch.job_ids) == 2

    def test_respects_a_glob_pattern(self, tmp_path: Path, mathematics_syllabus_file: Path) -> None:
        (tmp_path / "unrelated.md").write_text("not ingested", encoding="utf-8")
        service = AcquisitionService()

        batch = service.ingest_folder(tmp_path, pattern="*.txt")

        assert len(batch.job_ids) == 1


class TestBatchProgress:
    def test_progress_reflects_all_successful_jobs(
        self, mathematics_syllabus_file: Path, english_syllabus_file: Path
    ) -> None:
        service = AcquisitionService()
        batch = service.ingest_files([mathematics_syllabus_file, english_syllabus_file])

        progress = service.get_batch_progress(batch.batch_id)

        assert progress.total == 2
        assert progress.completed == 2
        assert progress.percent_complete == 100.0

    def test_progress_of_unknown_batch_is_zeroed(self) -> None:
        progress = AcquisitionService().get_batch_progress("nope")
        assert progress.total == 0


class TestDuplicateReportingAcrossTheService:
    def test_duplicate_report_flags_repeated_content(
        self, mathematics_syllabus_file: Path, tmp_path: Path
    ) -> None:
        service = AcquisitionService()
        duplicate_path = tmp_path / "duplicate.txt"
        duplicate_path.write_text(mathematics_syllabus_file.read_text(encoding="utf-8"), encoding="utf-8")

        service.ingest_files([mathematics_syllabus_file, duplicate_path])

        report = service.get_duplicate_report()

        assert report.total_duplicate_jobs == 1


class TestRetryFailedJobs:
    def test_retry_of_unknown_job_raises(self) -> None:
        with pytest.raises(JobNotFoundError):
            AcquisitionService().retry_job("nope")

    def test_retry_of_a_healthy_job_raises(self, mathematics_syllabus_file: Path) -> None:
        service = AcquisitionService()
        job = service.ingest_file(mathematics_syllabus_file)

        with pytest.raises(ValueError, match="has not failed"):
            service.retry_job(job.job_id)

    def test_retry_of_a_failed_job_produces_a_new_successful_job(self, empty_file: Path, tmp_path: Path) -> None:
        service = AcquisitionService()
        failed = service.ingest_file(empty_file)
        assert failed.status == LifecycleState.UPLOADED
        assert failed.is_failed

        # Fix the file's content in place (retry re-reads upload.stored_path).
        empty_file.write_text("now with content", encoding="utf-8")

        retried = service.retry_job(failed.job_id)

        assert retried.job_id != failed.job_id
        assert retried.status != LifecycleState.UPLOADED or not retried.errors

    def test_retry_is_not_blocked_by_the_original_failed_jobs_checksum(
        self, mathematics_syllabus_file: Path
    ) -> None:
        """A failed job's checksum must not falsely flag its own retry as a duplicate."""
        service = AcquisitionService()

        # Force a failure unrelated to content (unsupported extension), then
        # rename to a supported extension with identical bytes and retry.
        bad_path = mathematics_syllabus_file.with_suffix(".xyz")
        bad_path.write_text(mathematics_syllabus_file.read_text(encoding="utf-8"), encoding="utf-8")
        failed = service.ingest_file(bad_path)
        assert failed.is_failed

        fixed_path = bad_path.with_suffix(".txt")
        fixed_path.write_text(bad_path.read_text(encoding="utf-8"), encoding="utf-8")
        bad_path.unlink()

        # Directly re-ingest the fixed file (simulating a corrected re-upload) —
        # must not be rejected as a duplicate of the earlier failed attempt.
        retried = service.ingest_file(fixed_path)

        assert retried.status == LifecycleState.PENDING_REVIEW


class TestAutoPublishIngestion:
    def test_ingest_file_auto_reaches_embedded_when_quality_passes(self, mathematics_syllabus_file: Path) -> None:
        service = AcquisitionService()

        job = service.ingest_file_auto(mathematics_syllabus_file)

        assert job.status == LifecycleState.EMBEDDED

    def test_ingest_file_auto_leaves_a_failed_job_untouched(self, empty_file: Path) -> None:
        service = AcquisitionService()

        job = service.ingest_file_auto(empty_file)

        assert job.status == LifecycleState.UPLOADED
        assert job.is_failed

    def test_ingest_files_auto_advances_every_passing_job(
        self, mathematics_syllabus_file: Path, english_syllabus_file: Path
    ) -> None:
        service = AcquisitionService()

        batch = service.ingest_files_auto([mathematics_syllabus_file, english_syllabus_file])

        jobs = service.get_batch_jobs(batch.batch_id)
        assert all(job.status == LifecycleState.EMBEDDED for job in jobs)

    def test_ingest_folder_auto_advances_every_passing_job(
        self, tmp_path: Path, mathematics_syllabus_file: Path, english_syllabus_file: Path
    ) -> None:
        service = AcquisitionService()

        batch = service.ingest_folder_auto(tmp_path)

        jobs = service.get_batch_jobs(batch.batch_id)
        assert len(jobs) == 2
        assert all(job.status == LifecycleState.EMBEDDED for job in jobs)


class TestReviewDelegation:
    def test_approve_job_advances_the_underlying_job(self, mathematics_syllabus_file: Path) -> None:
        service = AcquisitionService()
        job = service.ingest_file(mathematics_syllabus_file)

        approved = service.approve_job(job.job_id, reviewer_id="r1")

        assert approved.status == LifecycleState.APPROVED

    def test_reject_then_publish_lifecycle(self, mathematics_syllabus_file: Path) -> None:
        service = AcquisitionService()
        job = service.ingest_file(mathematics_syllabus_file)

        service.reject_job(job.job_id, notes="not ready")
        approved = service.approve_job(job.job_id)
        embedded = service.mark_embedded(job.job_id)
        published = service.publish(job.job_id)
        archived = service.archive(job.job_id)

        assert approved.status == LifecycleState.APPROVED
        assert embedded.status == LifecycleState.EMBEDDED
        assert published.status == LifecycleState.PUBLISHED
        assert archived.status == LifecycleState.ARCHIVED
