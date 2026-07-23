"""
Integration tests for AcquisitionProcessor — real files through the real
pipeline (app.pipeline), real CKO generation (app.knowledge.generator),
and real quality scoring/gating (app.quality). No mocks: this is the same
"real fixtures end-to-end" style already used by
``tests/retrieval/test_retrieval_service.py``'s ``TestRetrievalAccuracy``.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.acquisition.jobs.exceptions import JobNotFoundError
from app.acquisition.models.lifecycle import InvalidTransitionError, LifecycleState
from app.acquisition.processing.processor import AcquisitionProcessor
from app.quality.review.models import ReviewDecision


class TestSuccessfulIngestion:
    def test_reaches_pending_review_with_a_generated_cko(self, mathematics_syllabus_file: Path) -> None:
        processor = AcquisitionProcessor()

        job = processor.process(mathematics_syllabus_file)

        assert job.status == LifecycleState.PENDING_REVIEW
        assert job.errors == []
        assert len(job.generated_ckos) >= 1

    def test_quality_score_is_attached(self, mathematics_syllabus_file: Path) -> None:
        processor = AcquisitionProcessor()

        job = processor.process(mathematics_syllabus_file)

        assert job.quality_score is not None
        assert 0.0 <= job.quality_score.overall_score <= 100.0

    def test_history_records_every_stage_in_order(self, mathematics_syllabus_file: Path) -> None:
        processor = AcquisitionProcessor()

        job = processor.process(mathematics_syllabus_file)

        assert [t.state for t in job.history] == [
            LifecycleState.VALIDATED,
            LifecycleState.EXTRACTED,
            LifecycleState.CLEANED,
            LifecycleState.DETECTED,
            LifecycleState.GENERATED,
            LifecycleState.PENDING_REVIEW,
        ]

    def test_detected_format_is_set_by_classification(self, mathematics_syllabus_file: Path) -> None:
        processor = AcquisitionProcessor()

        job = processor.process(mathematics_syllabus_file)

        assert job.detected_format is not None
        assert job.detected_format.value == "txt"


class TestValidationFailure:
    def test_empty_file_stops_at_uploaded(self, empty_file: Path) -> None:
        processor = AcquisitionProcessor()

        job = processor.process(empty_file)

        assert job.status == LifecycleState.UPLOADED
        assert any("empty" in e.lower() for e in job.errors)
        assert job.generated_ckos == []

    def test_unsupported_format_stops_at_uploaded(self, unsupported_format_file: Path) -> None:
        processor = AcquisitionProcessor()

        job = processor.process(unsupported_format_file)

        assert job.status == LifecycleState.UPLOADED
        assert any("Unsupported file extension" in e for e in job.errors)


class TestDuplicateDetection:
    def test_second_upload_of_identical_content_is_flagged(self, mathematics_syllabus_file: Path, tmp_path: Path) -> None:
        processor = AcquisitionProcessor()
        first = processor.process(mathematics_syllabus_file)

        duplicate_path = tmp_path / "a_copy.txt"
        duplicate_path.write_text(mathematics_syllabus_file.read_text(encoding="utf-8"), encoding="utf-8")
        second = processor.process(duplicate_path)

        assert second.status == LifecycleState.UPLOADED
        assert any(first.job_id in e for e in second.errors)


class TestCKODuplicateDetection:
    """
    Distinct from ``TestDuplicateDetection`` above: that class tests
    *file-checksum* duplicates caught before extraction even runs. This
    class tests *CKO-content* duplicates — two different source files
    that independently generate byte-identical Knowledge Object content —
    caught only after generation, against the Knowledge Repository.
    """

    def test_content_identical_cko_from_a_different_file_is_blocked(
        self, mathematics_syllabus_file: Path, tmp_path: Path
    ) -> None:
        from app.knowledge.repository.memory.repository import InMemoryKnowledgeRepository

        shared_repository = InMemoryKnowledgeRepository()
        first_processor = AcquisitionProcessor(knowledge_repository=shared_repository)
        first_job = first_processor.process(mathematics_syllabus_file)
        first_processor.approve(first_job.job_id)

        duplicate_path = tmp_path / "different_filename_same_content.txt"
        duplicate_path.write_text(mathematics_syllabus_file.read_text(encoding="utf-8"), encoding="utf-8")
        second_processor = AcquisitionProcessor(knowledge_repository=shared_repository)

        second_job = second_processor.process(duplicate_path)

        assert second_job.status == LifecycleState.DETECTED
        assert any("exact content duplicate" in e for e in second_job.errors)


class TestReviewAndApproval:
    def test_approve_advances_to_approved_and_saves_to_the_repository(self, mathematics_syllabus_file: Path) -> None:
        processor = AcquisitionProcessor()
        job = processor.process(mathematics_syllabus_file)

        approved = processor.approve(job.job_id, reviewer_id="reviewer-1", notes="Looks good.")

        assert approved.status == LifecycleState.APPROVED
        assert processor._knowledge_repository.count() == len(job.generated_ckos)  # noqa: SLF001

    def test_approve_records_a_review(self, mathematics_syllabus_file: Path) -> None:
        processor = AcquisitionProcessor()
        job = processor.process(mathematics_syllabus_file)

        processor.approve(job.job_id, reviewer_id="reviewer-1")

        history = processor._review_service.get_history(job.job_id)  # noqa: SLF001
        assert history[-1].decision == ReviewDecision.APPROVED

    def test_reject_keeps_the_job_at_pending_review(self, mathematics_syllabus_file: Path) -> None:
        processor = AcquisitionProcessor()
        job = processor.process(mathematics_syllabus_file)

        rejected = processor.reject(job.job_id, notes="Needs more examples.")

        assert rejected.status == LifecycleState.PENDING_REVIEW
        history = processor._review_service.get_history(job.job_id)  # noqa: SLF001
        assert history[-1].decision == ReviewDecision.REJECTED

    def test_request_changes_keeps_the_job_at_pending_review(self, mathematics_syllabus_file: Path) -> None:
        processor = AcquisitionProcessor()
        job = processor.process(mathematics_syllabus_file)

        result = processor.request_changes(job.job_id, notes="Fix the summary section.")

        assert result.status == LifecycleState.PENDING_REVIEW

    def test_approve_of_unknown_job_raises(self) -> None:
        with pytest.raises(JobNotFoundError):
            AcquisitionProcessor().approve("nope")


class TestPostApprovalLifecycle:
    def test_full_lifecycle_to_archived(self, mathematics_syllabus_file: Path) -> None:
        processor = AcquisitionProcessor()
        job = processor.process(mathematics_syllabus_file)
        processor.approve(job.job_id)

        embedded = processor.mark_embedded(job.job_id)
        assert embedded.status == LifecycleState.EMBEDDED

        published = processor.publish(job.job_id)
        assert published.status == LifecycleState.PUBLISHED

        archived = processor.archive(job.job_id)
        assert archived.status == LifecycleState.ARCHIVED

    def test_can_archive_directly_from_approved(self, mathematics_syllabus_file: Path) -> None:
        processor = AcquisitionProcessor()
        job = processor.process(mathematics_syllabus_file)
        processor.approve(job.job_id)

        archived = processor.archive(job.job_id)

        assert archived.status == LifecycleState.ARCHIVED

    def test_cannot_advance_past_archived(self, mathematics_syllabus_file: Path) -> None:
        processor = AcquisitionProcessor()
        job = processor.process(mathematics_syllabus_file)
        processor.approve(job.job_id)
        processor.archive(job.job_id)

        with pytest.raises(InvalidTransitionError):
            processor.publish(job.job_id)

    def test_cannot_approve_an_already_approved_job(self, mathematics_syllabus_file: Path) -> None:
        processor = AcquisitionProcessor()
        job = processor.process(mathematics_syllabus_file)
        processor.approve(job.job_id)

        with pytest.raises(InvalidTransitionError):
            processor.approve(job.job_id)
