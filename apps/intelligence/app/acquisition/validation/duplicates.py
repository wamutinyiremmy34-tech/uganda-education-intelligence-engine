"""
BaseDuplicateDetector — abstract contract for detecting whether an
upload's checksum matches a job already on record.

Checking for duplicates is treated as a validation concern (does this
upload proceed, or is it a repeat of already-ingested content?) — the
checksum itself is generated in ``app.acquisition.upload``; duplicate
*reporting* (a summary across many jobs) lives in
``app.acquisition.reports``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.acquisition.jobs.repository import BaseJobRepository


class BaseDuplicateDetector(ABC):
    """Abstract contract: check a checksum against already-known jobs."""

    @abstractmethod
    def is_duplicate(self, checksum: str) -> bool:
        """True if *checksum* matches an already-stored job."""
        ...

    @abstractmethod
    def find_existing(self, checksum: str) -> str | None:
        """Return the job id already holding *checksum*, or ``None``."""
        ...


class ChecksumDuplicateDetector(BaseDuplicateDetector):
    """
    Checks a checksum against every job currently in an injected
    ``BaseJobRepository`` — skipping jobs that failed before reaching
    ``GENERATED`` (``AcquisitionJob.is_failed``). A failed job's checksum
    must not permanently block re-ingesting the same file: retrying a
    failed job (see ``AcquisitionService.retry_job``) re-submits its
    original upload path through ``process()`` again, which would
    otherwise immediately flag itself as "already ingested."
    """

    def __init__(self, job_repository: BaseJobRepository) -> None:
        self._jobs = job_repository

    def is_duplicate(self, checksum: str) -> bool:
        return self.find_existing(checksum) is not None

    def find_existing(self, checksum: str) -> str | None:
        for job in self._jobs.list_all():
            if job.upload.checksum == checksum and not job.is_failed:
                return job.job_id
        return None
