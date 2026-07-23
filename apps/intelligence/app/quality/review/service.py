"""ReviewService — the human review workflow's facade."""

from __future__ import annotations

from app.quality.review.models import ReviewDecision, ReviewRecord
from app.quality.review.repository import BaseReviewRepository, InMemoryReviewRepository
from app.quality.scoring.models import QualityScore


class ReviewService:
    def __init__(self, repository: BaseReviewRepository | None = None) -> None:
        self._repository = repository or InMemoryReviewRepository()

    def submit_review(
        self,
        job_id: str,
        *,
        decision: ReviewDecision,
        reviewer_id: str | None = None,
        notes: str | None = None,
        quality_score: QualityScore | None = None,
    ) -> ReviewRecord:
        record = ReviewRecord(
            job_id=job_id,
            reviewer_id=reviewer_id,
            decision=decision,
            notes=notes,
            quality_score=quality_score,
        )
        return self._repository.save(record)

    def get_history(self, job_id: str) -> list[ReviewRecord]:
        return self._repository.list_for_job(job_id)

    def get_latest(self, job_id: str) -> ReviewRecord | None:
        return self._repository.latest_for_job(job_id)
