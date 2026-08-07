"""
Result/report models for the Bulk JSON Import Engine.

``ImportReport`` is a *single import run's* outcome — distinct from
``app.acquisition.reports.statistics.AcquisitionStatistics``, which is a
lifetime aggregate across every acquisition job ever run. The two are not
interchangeable and this module does not extend/alias that one.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field

# Hard cap on how many per-item results are echoed back in an HTTP response
# body — a run of tens of thousands of files must not produce a
# multi-megabyte JSON response. The full, uncapped list is always available
# via logs (CLI runs also print every skipped/failed item to stdout).
MAX_REPORTED_ITEMS = 1000


class ImportOutcome(StrEnum):
    """What happened to one source item during a bulk import run."""

    IMPORTED = "imported"
    DUPLICATE = "duplicate"
    INVALID = "invalid"
    EMBEDDING_FAILED = "embedding_failed"
    INDEXING_FAILED = "indexing_failed"
    DATABASE_FAILED = "database_failed"


class ImportItemResult(BaseModel):
    """One source item's outcome — one per file/ZIP entry."""

    model_config = {"frozen": True}

    source_name: str
    cko_id: str | None = Field(default=None)
    outcome: ImportOutcome
    detail: str | None = Field(default=None, description="Human-readable reason, set for every non-IMPORTED outcome.")


class ImportReport(BaseModel):
    """
    The full outcome of one bulk import run — matches the API response
    shape requested for ``POST /knowledge/import-json`` and the CLI's
    printed report.

    ``success`` is ``False`` if *any* file was invalid or failed to embed/
    index/save, even if other files in the same run imported successfully
    — a caller must not read ``success: true`` as "every single file made
    it in" unless it also checks ``invalid``/``*_failures`` are all zero,
    which ``success`` already encodes for them.
    """

    model_config = {"frozen": True}

    success: bool
    total_files: int = Field(default=0, ge=0)
    imported: int = Field(default=0, ge=0)
    duplicates: int = Field(default=0, ge=0)
    invalid: int = Field(default=0, ge=0)
    embedding_failures: int = Field(default=0, ge=0)
    indexing_failures: int = Field(default=0, ge=0)
    database_failures: int = Field(default=0, ge=0)
    duration_seconds: float = Field(default=0.0, ge=0.0)
    average_processing_time_seconds: float = Field(default=0.0, ge=0.0)
    imported_cko_ids: list[str] = Field(default_factory=list)
    items: list[ImportItemResult] = Field(
        default_factory=list,
        description=f"Per-item results, capped at {MAX_REPORTED_ITEMS} entries — see logs for the full list on larger runs.",
    )

    @staticmethod
    def build(
        *,
        total_files: int,
        imported_cko_ids: list[str],
        duplicates: int,
        invalid: int,
        embedding_failures: int,
        indexing_failures: int,
        database_failures: int,
        duration_seconds: float,
        items: list[ImportItemResult],
    ) -> ImportReport:
        """Assemble a report, computing ``success`` and the average processing time consistently."""
        success = invalid == 0 and embedding_failures == 0 and indexing_failures == 0 and database_failures == 0
        average = duration_seconds / total_files if total_files else 0.0
        return ImportReport(
            success=success,
            total_files=total_files,
            imported=len(imported_cko_ids),
            duplicates=duplicates,
            invalid=invalid,
            embedding_failures=embedding_failures,
            indexing_failures=indexing_failures,
            database_failures=database_failures,
            duration_seconds=duration_seconds,
            average_processing_time_seconds=average,
            imported_cko_ids=imported_cko_ids,
            items=items[:MAX_REPORTED_ITEMS],
        )
