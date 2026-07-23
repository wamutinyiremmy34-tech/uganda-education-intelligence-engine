"""BaseJobRepository — abstract contract for storing AcquisitionJobs, plus an in-memory implementation."""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.acquisition.models.lifecycle import LifecycleState
from app.acquisition.models.models import AcquisitionJob


class BaseJobRepository(ABC):
    """Abstract repository for storing and retrieving ``AcquisitionJob``s."""

    @abstractmethod
    def create(self, job: AcquisitionJob) -> AcquisitionJob:
        """
        Persist a new job.

        Raises:
            DuplicateJobError: If a job with the same ``job_id`` already exists.
        """
        ...

    @abstractmethod
    def get_by_id(self, job_id: str) -> AcquisitionJob | None:
        """Return the job with the given id, or ``None`` if not found."""
        ...

    @abstractmethod
    def update(self, job: AcquisitionJob) -> AcquisitionJob:
        """
        Overwrite an existing job with a new revision of itself.

        Raises:
            JobNotFoundError: If no job with this ``job_id`` is stored yet.
        """
        ...

    @abstractmethod
    def list_all(self) -> list[AcquisitionJob]:
        """Return every stored job."""
        ...

    @abstractmethod
    def list_by_batch(self, batch_id: str) -> list[AcquisitionJob]:
        """Return every stored job belonging to *batch_id*."""
        ...

    @abstractmethod
    def list_by_status(self, status: LifecycleState) -> list[AcquisitionJob]:
        """Return every stored job currently at *status*."""
        ...
