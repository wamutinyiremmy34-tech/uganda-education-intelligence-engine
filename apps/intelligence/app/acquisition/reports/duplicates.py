"""DuplicateReportBuilder — summarises checksum collisions across a set of jobs."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.acquisition.models.models import AcquisitionJob


class DuplicateGroup(BaseModel):
    """Every job id sharing one checksum."""

    model_config = {"frozen": True}

    checksum: str
    job_ids: list[str] = Field(..., min_length=2)


class DuplicateReport(BaseModel):
    """Every checksum shared by more than one job."""

    model_config = {"frozen": True}

    groups: list[DuplicateGroup] = Field(default_factory=list)

    @property
    def total_duplicate_jobs(self) -> int:
        """How many jobs are redundant copies (every group member after the first)."""
        return sum(len(group.job_ids) - 1 for group in self.groups)


class DuplicateReportBuilder:
    """Builds a ``DuplicateReport`` by grouping jobs on ``upload.checksum``."""

    def build(self, jobs: list[AcquisitionJob]) -> DuplicateReport:
        by_checksum: dict[str, list[str]] = {}
        for job in jobs:
            by_checksum.setdefault(job.upload.checksum, []).append(job.job_id)

        groups = [
            DuplicateGroup(checksum=checksum, job_ids=job_ids)
            for checksum, job_ids in by_checksum.items()
            if len(job_ids) > 1
        ]
        return DuplicateReport(groups=groups)
