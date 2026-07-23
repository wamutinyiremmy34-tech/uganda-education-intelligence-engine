"""Tests for InMemoryJobRepository."""

from __future__ import annotations

import pytest

from app.acquisition.jobs.exceptions import DuplicateJobError, JobNotFoundError
from app.acquisition.jobs.memory import InMemoryJobRepository
from app.acquisition.models.lifecycle import LifecycleState
from app.acquisition.models.models import AcquisitionJob, UploadedDocument


def _job(batch_id: str | None = None, status: LifecycleState = LifecycleState.UPLOADED) -> AcquisitionJob:
    upload = UploadedDocument(original_filename="doc.txt", stored_path="/tmp/doc.txt", checksum="x", size_bytes=1)
    return AcquisitionJob(batch_id=batch_id, upload=upload, status=status)


class TestInMemoryJobRepository:
    def test_create_then_get_by_id(self) -> None:
        repo = InMemoryJobRepository()
        job = _job()

        repo.create(job)

        assert repo.get_by_id(job.job_id) == job

    def test_get_by_id_of_unknown_job_returns_none(self) -> None:
        assert InMemoryJobRepository().get_by_id("nope") is None

    def test_create_twice_raises_duplicate(self) -> None:
        repo = InMemoryJobRepository()
        job = _job()
        repo.create(job)

        with pytest.raises(DuplicateJobError):
            repo.create(job)

    def test_update_of_unknown_job_raises_not_found(self) -> None:
        with pytest.raises(JobNotFoundError):
            InMemoryJobRepository().update(_job())

    def test_update_bumps_updated_at(self) -> None:
        repo = InMemoryJobRepository()
        job = _job()
        repo.create(job)

        updated = repo.update(job)

        assert updated.updated_at >= job.updated_at

    def test_list_all_returns_every_job(self) -> None:
        repo = InMemoryJobRepository()
        a, b = _job(), _job()
        repo.create(a)
        repo.create(b)

        assert set(j.job_id for j in repo.list_all()) == {a.job_id, b.job_id}

    def test_list_by_batch_filters_correctly(self) -> None:
        repo = InMemoryJobRepository()
        mine = _job(batch_id="batch-1")
        other = _job(batch_id="batch-2")
        repo.create(mine)
        repo.create(other)

        assert repo.list_by_batch("batch-1") == [mine]

    def test_list_by_status_filters_correctly(self) -> None:
        repo = InMemoryJobRepository()
        uploaded = _job(status=LifecycleState.UPLOADED)
        validated = _job(status=LifecycleState.VALIDATED)
        repo.create(uploaded)
        repo.create(validated)

        assert repo.list_by_status(LifecycleState.VALIDATED) == [validated]
