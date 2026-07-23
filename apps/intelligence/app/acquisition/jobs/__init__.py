"""Acquisition job storage: repository interface + in-memory implementation, plus exceptions."""

from __future__ import annotations

from app.acquisition.jobs.exceptions import AcquisitionJobError, DuplicateJobError, JobNotFoundError
from app.acquisition.jobs.memory import InMemoryJobRepository
from app.acquisition.jobs.repository import BaseJobRepository

__all__ = [
    "AcquisitionJobError",
    "BaseJobRepository",
    "DuplicateJobError",
    "InMemoryJobRepository",
    "JobNotFoundError",
]
