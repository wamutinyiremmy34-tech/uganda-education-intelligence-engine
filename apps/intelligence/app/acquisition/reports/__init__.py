"""Batch progress, duplicate, and aggregate statistics reporting."""

from __future__ import annotations

from app.acquisition.reports.duplicates import (
    DuplicateGroup,
    DuplicateReport,
    DuplicateReportBuilder,
)
from app.acquisition.reports.progress import BatchProgressReportBuilder
from app.acquisition.reports.statistics import (
    AcquisitionStatistics,
    AcquisitionStatisticsBuilder,
    FailedDocumentSummary,
)

__all__ = [
    "BatchProgressReportBuilder",
    "DuplicateGroup",
    "DuplicateReport",
    "DuplicateReportBuilder",
    "AcquisitionStatistics",
    "AcquisitionStatisticsBuilder",
    "FailedDocumentSummary",
]
