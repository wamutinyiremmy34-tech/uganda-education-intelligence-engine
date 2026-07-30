"""
SQLJobRepository — the production ``BaseJobRepository`` implementation,
backed by the ``acquisition_jobs`` table via an injected SQLAlchemy
``Session``.

Replaces ``InMemoryJobRepository`` as the default wired into
``AcquisitionProcessor`` in production (see
``app.api.dependencies.acquisition.get_acquisition_service``) — acquisition
job state (upload metadata, lifecycle history, generated CKO ids, quality
scores, errors/warnings) previously lived only in per-process memory and
was lost on every restart/redeploy, and could never be consistent across
multiple uvicorn workers. ``InMemoryJobRepository`` itself is unchanged and
still used directly by the existing unit test suite
(``tests/acquisition/test_jobs_repository.py`` and friends) — this is an
additive backend, not a replacement of the abstraction.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.acquisition.jobs.exceptions import DuplicateJobError, JobNotFoundError
from app.acquisition.jobs.orm import AcquisitionJobORM
from app.acquisition.jobs.repository import BaseJobRepository
from app.acquisition.models.lifecycle import LifecycleState
from app.acquisition.models.models import AcquisitionJob


def _to_row(job: AcquisitionJob) -> AcquisitionJobORM:
    return AcquisitionJobORM(
        job_id=job.job_id,
        batch_id=job.batch_id,
        status=job.status.value,
        payload=job.model_dump_json(),
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


def _apply(row: AcquisitionJobORM, job: AcquisitionJob) -> None:
    row.batch_id = job.batch_id
    row.status = job.status.value
    row.payload = job.model_dump_json()
    row.updated_at = job.updated_at


def _from_row(row: AcquisitionJobORM) -> AcquisitionJob:
    return AcquisitionJob.model_validate_json(row.payload)


class SQLJobRepository(BaseJobRepository):
    """``BaseJobRepository`` backed by the ``acquisition_jobs`` table."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, job: AcquisitionJob) -> AcquisitionJob:
        if self._session.get(AcquisitionJobORM, job.job_id) is not None:
            raise DuplicateJobError(job.job_id)
        self._session.add(_to_row(job))
        self._session.flush()
        return job

    def get_by_id(self, job_id: str) -> AcquisitionJob | None:
        row = self._session.get(AcquisitionJobORM, job_id)
        return _from_row(row) if row is not None else None

    def update(self, job: AcquisitionJob) -> AcquisitionJob:
        row = self._session.get(AcquisitionJobORM, job.job_id)
        if row is None:
            raise JobNotFoundError(job.job_id)
        updated = job.model_copy(update={"updated_at": datetime.now(tz=UTC)})
        _apply(row, updated)
        self._session.flush()
        return updated

    def list_all(self) -> list[AcquisitionJob]:
        rows = self._session.execute(select(AcquisitionJobORM)).scalars().all()
        return [_from_row(row) for row in rows]

    def list_by_batch(self, batch_id: str) -> list[AcquisitionJob]:
        rows = (
            self._session.execute(select(AcquisitionJobORM).where(AcquisitionJobORM.batch_id == batch_id))
            .scalars()
            .all()
        )
        return [_from_row(row) for row in rows]

    def list_by_status(self, status: LifecycleState) -> list[AcquisitionJob]:
        rows = (
            self._session.execute(select(AcquisitionJobORM).where(AcquisitionJobORM.status == status.value))
            .scalars()
            .all()
        )
        return [_from_row(row) for row in rows]


def _utcnow_from(job: AcquisitionJob) -> "datetime":  # noqa: UP037 - forward ref avoids a module-level import cycle risk
    from datetime import UTC, datetime

    return datetime.now(tz=UTC)
