"""Tests for BatchProgressReportBuilder and DuplicateReportBuilder."""

from __future__ import annotations

from app.acquisition.models.lifecycle import LifecycleState
from app.acquisition.models.models import AcquisitionJob, UploadedDocument
from app.acquisition.reports.duplicates import DuplicateReportBuilder
from app.acquisition.reports.progress import BatchProgressReportBuilder


def _job(checksum: str, status: LifecycleState, errors: list[str] | None = None) -> AcquisitionJob:
    upload = UploadedDocument(original_filename="doc.txt", stored_path="/tmp/doc.txt", checksum=checksum, size_bytes=1)
    return AcquisitionJob(upload=upload, status=status, errors=errors or [])


class TestBatchProgressReportBuilder:
    def test_empty_batch_returns_zeroed_progress(self) -> None:
        report = BatchProgressReportBuilder().build("b1", [])
        assert report.total == 0
        assert report.percent_complete == 0.0

    def test_counts_completed_failed_and_in_progress(self) -> None:
        jobs = [
            _job("c1", LifecycleState.PENDING_REVIEW),
            _job("c2", LifecycleState.UPLOADED, errors=["bad"]),
            _job("c3", LifecycleState.CLEANED),
        ]

        report = BatchProgressReportBuilder().build("b1", jobs)

        assert report.total == 3
        assert report.completed == 1
        assert report.failed == 1
        assert report.in_progress == 1

    def test_percent_complete_counts_both_completed_and_failed(self) -> None:
        jobs = [_job("c1", LifecycleState.APPROVED), _job("c2", LifecycleState.UPLOADED, errors=["bad"])]

        report = BatchProgressReportBuilder().build("b1", jobs)

        assert report.percent_complete == 100.0


class TestDuplicateReportBuilder:
    def test_no_duplicates_yields_no_groups(self) -> None:
        jobs = [_job("c1", LifecycleState.UPLOADED), _job("c2", LifecycleState.UPLOADED)]

        report = DuplicateReportBuilder().build(jobs)

        assert report.groups == []
        assert report.total_duplicate_jobs == 0

    def test_matching_checksums_form_a_group(self) -> None:
        jobs = [
            _job("same", LifecycleState.UPLOADED),
            _job("same", LifecycleState.UPLOADED),
            _job("different", LifecycleState.UPLOADED),
        ]

        report = DuplicateReportBuilder().build(jobs)

        assert len(report.groups) == 1
        assert report.groups[0].checksum == "same"
        assert len(report.groups[0].job_ids) == 2
        assert report.total_duplicate_jobs == 1
