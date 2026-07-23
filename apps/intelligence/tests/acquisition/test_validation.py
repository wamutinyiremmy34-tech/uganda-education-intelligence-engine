"""Tests for UploadValidator and ChecksumDuplicateDetector."""

from __future__ import annotations

from app.acquisition.jobs.memory import InMemoryJobRepository
from app.acquisition.models.lifecycle import LifecycleState
from app.acquisition.models.models import AcquisitionJob, UploadedDocument
from app.acquisition.validation.duplicates import ChecksumDuplicateDetector
from app.acquisition.validation.validator import UploadValidator
from app.pipeline.models import DocumentFormat


def _upload(filename: str = "doc.txt", size_bytes: int = 100, checksum: str = "abc") -> UploadedDocument:
    return UploadedDocument(original_filename=filename, stored_path=f"/tmp/{filename}", checksum=checksum, size_bytes=size_bytes)


class TestUploadValidator:
    def test_valid_upload_has_no_errors(self) -> None:
        assert UploadValidator().validate(_upload()) == []

    def test_empty_file_is_rejected(self) -> None:
        errors = UploadValidator().validate(_upload(size_bytes=0))
        assert any("empty" in e.lower() for e in errors)

    def test_oversized_file_is_rejected(self) -> None:
        validator = UploadValidator(max_size_bytes=1000)
        errors = validator.validate(_upload(size_bytes=2000))
        assert any("exceeds" in e for e in errors)

    def test_markdown_upload_has_no_errors(self) -> None:
        assert UploadValidator().validate(_upload(filename="doc.md")) == []

    def test_unsupported_extension_is_rejected(self) -> None:
        errors = UploadValidator().validate(_upload(filename="doc.xyz"))
        assert any("Unsupported file extension" in e for e in errors)

    def test_disallowed_but_known_format_is_rejected(self) -> None:
        validator = UploadValidator(allowed_formats=frozenset({DocumentFormat.PDF}))
        errors = validator.validate(_upload(filename="doc.txt"))
        assert any("not permitted" in e for e in errors)

    def test_multiple_problems_are_all_reported(self) -> None:
        errors = UploadValidator().validate(_upload(filename="doc.xyz", size_bytes=0))
        assert len(errors) == 2


class TestChecksumDuplicateDetector:
    def test_no_jobs_means_no_duplicate(self) -> None:
        detector = ChecksumDuplicateDetector(InMemoryJobRepository())
        assert detector.is_duplicate("abc") is False
        assert detector.find_existing("abc") is None

    def test_matching_checksum_is_detected(self) -> None:
        repo = InMemoryJobRepository()
        job = AcquisitionJob(upload=_upload(checksum="matching-checksum"))
        repo.create(job)

        detector = ChecksumDuplicateDetector(repo)

        assert detector.is_duplicate("matching-checksum") is True
        assert detector.find_existing("matching-checksum") == job.job_id

    def test_different_checksum_is_not_a_duplicate(self) -> None:
        repo = InMemoryJobRepository()
        repo.create(AcquisitionJob(upload=_upload(checksum="one")))

        detector = ChecksumDuplicateDetector(repo)

        assert detector.is_duplicate("two") is False

    def test_a_failed_jobs_checksum_is_not_treated_as_a_duplicate(self) -> None:
        """A failed job must not permanently block retrying the same file — see AcquisitionService.retry_job."""
        repo = InMemoryJobRepository()
        failed_job = AcquisitionJob(
            upload=_upload(checksum="matching-checksum"),
            status=LifecycleState.UPLOADED,
            errors=["Something went wrong."],
        )
        repo.create(failed_job)

        detector = ChecksumDuplicateDetector(repo)

        assert detector.is_duplicate("matching-checksum") is False
        assert detector.find_existing("matching-checksum") is None
