"""BatchProgressReportBuilder — aggregates a batch's jobs into a BatchProgress summary."""

from __future__ import annotations

from app.acquisition.models.lifecycle import LifecycleState
from app.acquisition.models.models import AcquisitionJob, BatchProgress

_COMPLETED_STATES: frozenset[LifecycleState] = frozenset(
    {
        LifecycleState.PENDING_REVIEW,
        LifecycleState.APPROVED,
        LifecycleState.EMBEDDED,
        LifecycleState.PUBLISHED,
        LifecycleState.ARCHIVED,
    }
)


class BatchProgressReportBuilder:
    """Builds a ``BatchProgress`` summary from a batch's ``AcquisitionJob``s."""

    def build(self, batch_id: str, jobs: list[AcquisitionJob]) -> BatchProgress:
        total = len(jobs)
        if total == 0:
            return BatchProgress(batch_id=batch_id)

        completed = sum(1 for job in jobs if job.status in _COMPLETED_STATES)
        failed = sum(1 for job in jobs if job.is_failed)
        in_progress = total - completed - failed

        return BatchProgress(
            batch_id=batch_id,
            total=total,
            completed=completed,
            failed=failed,
            in_progress=max(0, in_progress),
            percent_complete=((completed + failed) / total) * 100.0,
        )
