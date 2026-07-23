"""Tests for AcquisitionJob, UploadedDocument, BatchJob, BatchProgress."""

from __future__ import annotations

from app.acquisition.models.lifecycle import LifecycleState
from app.acquisition.models.models import AcquisitionJob, BatchJob, BatchProgress, UploadedDocument


def _upload(checksum: str = "abc123") -> UploadedDocument:
    return UploadedDocument(
        original_filename="doc.txt", stored_path="/tmp/doc.txt", checksum=checksum, size_bytes=100
    )


class TestUploadedDocument:
    def test_generates_a_unique_upload_id_by_default(self) -> None:
        assert _upload().upload_id != _upload().upload_id

    def test_is_frozen(self) -> None:
        import pytest
        from pydantic import ValidationError

        upload = _upload()
        with pytest.raises(ValidationError):
            upload.checksum = "changed"  # type: ignore[misc]


class TestAcquisitionJob:
    def test_defaults_to_uploaded_status(self) -> None:
        job = AcquisitionJob(upload=_upload())
        assert job.status == LifecycleState.UPLOADED
        assert job.history == []
        assert job.generated_ckos == []
        assert job.quality_score is None

    def test_is_failed_false_when_no_errors(self) -> None:
        job = AcquisitionJob(upload=_upload())
        assert job.is_failed is False

    def test_is_failed_true_when_errors_before_generation(self) -> None:
        job = AcquisitionJob(upload=_upload(), errors=["bad file"])
        assert job.is_failed is True

    def test_is_failed_false_once_past_generation_even_with_errors_recorded(self) -> None:
        job = AcquisitionJob(upload=_upload(), status=LifecycleState.PENDING_REVIEW, errors=["a minor issue"])
        assert job.is_failed is False


class TestBatchJob:
    def test_generates_a_unique_batch_id_by_default(self) -> None:
        assert BatchJob().batch_id != BatchJob().batch_id

    def test_defaults_to_empty_job_ids(self) -> None:
        assert BatchJob().job_ids == []


class TestBatchProgress:
    def test_defaults(self) -> None:
        progress = BatchProgress(batch_id="b1")
        assert progress.total == 0
        assert progress.percent_complete == 0.0
