"""Exception hierarchy for persisted bulk-import run history."""

from __future__ import annotations


class ImportJobHistoryError(Exception):
    """Base class for every error raised by import-job history storage."""


class ImportJobNotFoundError(ImportJobHistoryError):
    """Raised when an operation references an unknown import job id."""

    def __init__(self, import_job_id: str) -> None:
        self.import_job_id = import_job_id
        super().__init__(f"Import job '{import_job_id}' was not found.")
