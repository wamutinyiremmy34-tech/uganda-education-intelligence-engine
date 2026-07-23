"""InMemoryJobRepository — a dict-backed BaseJobRepository."""

from __future__ import annotations

from datetime import UTC, datetime

from app.acquisition.jobs.exceptions import DuplicateJobError, JobNotFoundError
from app.acquisition.jobs.repository import BaseJobRepository
from app.acquisition.models.lifecycle import LifecycleState
from app.acquisition.models.models import AcquisitionJob


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


class InMemoryJobRepository(BaseJobRepository):
    """In-memory ``BaseJobRepository`` backed by a plain ``dict``."""

    def __init__(self) -> None:
        self._store: dict[str, AcquisitionJob] = {}

    def create(self, job: AcquisitionJob) -> AcquisitionJob:
        if job.job_id in self._store:
            raise DuplicateJobError(job.job_id)
        self._store[job.job_id] = job
        return job

    def get_by_id(self, job_id: str) -> AcquisitionJob | None:
        return self._store.get(job_id)

    def update(self, job: AcquisitionJob) -> AcquisitionJob:
        if job.job_id not in self._store:
            raise JobNotFoundError(job.job_id)
        updated = job.model_copy(update={"updated_at": _utcnow()})
        self._store[job.job_id] = updated
        return updated

    def list_all(self) -> list[AcquisitionJob]:
        return list(self._store.values())

    def list_by_batch(self, batch_id: str) -> list[AcquisitionJob]:
        return [job for job in self._store.values() if job.batch_id == batch_id]

    def list_by_status(self, status: LifecycleState) -> list[AcquisitionJob]:
        return [job for job in self._store.values() if job.status == status]
