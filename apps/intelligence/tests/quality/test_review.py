"""Tests for the human review workflow: repository + ReviewService."""

from __future__ import annotations

from app.quality.review.models import ReviewDecision
from app.quality.review.repository import InMemoryReviewRepository
from app.quality.review.service import ReviewService
from app.quality.scoring.models import QualityScore


class TestInMemoryReviewRepository:
    def test_list_for_job_returns_empty_when_none_saved(self) -> None:
        assert InMemoryReviewRepository().list_for_job("job-1") == []

    def test_latest_for_job_returns_none_when_none_saved(self) -> None:
        assert InMemoryReviewRepository().latest_for_job("job-1") is None


class TestReviewService:
    def test_submit_review_then_get_history(self) -> None:
        service = ReviewService()

        service.submit_review("job-1", decision=ReviewDecision.APPROVED, reviewer_id="r1", notes="Looks good.")

        history = service.get_history("job-1")
        assert len(history) == 1
        assert history[0].decision == ReviewDecision.APPROVED
        assert history[0].reviewer_id == "r1"

    def test_multiple_reviews_are_kept_in_order(self) -> None:
        service = ReviewService()

        service.submit_review("job-1", decision=ReviewDecision.CHANGES_REQUESTED, notes="Needs more examples.")
        service.submit_review("job-1", decision=ReviewDecision.APPROVED, notes="Fixed.")

        history = service.get_history("job-1")
        assert [r.decision for r in history] == [ReviewDecision.CHANGES_REQUESTED, ReviewDecision.APPROVED]

    def test_get_latest_returns_the_most_recent_review(self) -> None:
        service = ReviewService()
        service.submit_review("job-1", decision=ReviewDecision.REJECTED)
        service.submit_review("job-1", decision=ReviewDecision.APPROVED)

        assert service.get_latest("job-1").decision == ReviewDecision.APPROVED  # type: ignore[union-attr]

    def test_reviews_are_isolated_per_job(self) -> None:
        service = ReviewService()
        service.submit_review("job-1", decision=ReviewDecision.APPROVED)

        assert service.get_history("job-2") == []

    def test_carries_the_quality_score_that_was_seen(self) -> None:
        service = ReviewService()
        score = QualityScore(
            extraction_score=80.0, classification_score=80.0, metadata_score=80.0, overall_score=80.0, passed=True
        )

        service.submit_review("job-1", decision=ReviewDecision.APPROVED, quality_score=score)

        assert service.get_latest("job-1").quality_score == score  # type: ignore[union-attr]
