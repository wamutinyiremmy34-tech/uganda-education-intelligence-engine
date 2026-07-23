"""BaseReviewRepository — abstract contract for storing ReviewRecords, plus an in-memory implementation."""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.quality.review.models import ReviewRecord


class BaseReviewRepository(ABC):
    """Abstract repository for storing and retrieving ``ReviewRecord``s. Append-only — reviews are never edited."""

    @abstractmethod
    def save(self, record: ReviewRecord) -> ReviewRecord:
        """Append a new review record."""
        ...

    @abstractmethod
    def list_for_job(self, job_id: str) -> list[ReviewRecord]:
        """Return every review recorded for *job_id*, in the order they were saved."""
        ...

    @abstractmethod
    def latest_for_job(self, job_id: str) -> ReviewRecord | None:
        """Return the most recently saved review for *job_id*, or ``None`` if none exist."""
        ...


class InMemoryReviewRepository(BaseReviewRepository):
    """In-memory ``BaseReviewRepository`` backed by a plain ``list``, keyed by job id."""

    def __init__(self) -> None:
        self._store: dict[str, list[ReviewRecord]] = {}

    def save(self, record: ReviewRecord) -> ReviewRecord:
        self._store.setdefault(record.job_id, []).append(record)
        return record

    def list_for_job(self, job_id: str) -> list[ReviewRecord]:
        return list(self._store.get(job_id, []))

    def latest_for_job(self, job_id: str) -> ReviewRecord | None:
        records = self._store.get(job_id)
        return records[-1] if records else None
