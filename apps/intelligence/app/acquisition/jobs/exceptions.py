"""Exception hierarchy for acquisition job storage and lifecycle transitions."""

from __future__ import annotations


class AcquisitionJobError(Exception):
    """Base class for every error raised by job storage or lifecycle handling."""


class DuplicateJobError(AcquisitionJobError):
    """Raised by ``create()`` when a job with the same id already exists."""

    def __init__(self, job_id: str) -> None:
        self.job_id = job_id
        super().__init__(f"AcquisitionJob '{job_id}' already exists.")


class JobNotFoundError(AcquisitionJobError):
    """Raised when an operation references an unknown job id."""

    def __init__(self, job_id: str) -> None:
        self.job_id = job_id
        super().__init__(f"AcquisitionJob '{job_id}' was not found.")
