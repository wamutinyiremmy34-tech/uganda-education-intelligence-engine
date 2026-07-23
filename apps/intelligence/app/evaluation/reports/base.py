"""
BaseReportGenerator — abstract contract for turning EvaluationRecords into
an EvaluationReport.

No implementation exists yet — aggregation strategy (how records are
grouped, what summary statistics are computed beyond the base
``average_score`` / ``pass_rate`` properties) is left to concrete
subclasses added in a later milestone.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.evaluation.reports.models import EvaluationRecord, EvaluationReport


class BaseReportGenerator(ABC):
    """Abstract base class for evaluation report generators."""

    @abstractmethod
    def generate(self, records: list[EvaluationRecord], *, title: str) -> EvaluationReport:
        """
        Build an ``EvaluationReport`` titled *title* from *records*.

        Args:
            records: The evaluated responses to include.
            title: Human-readable title for the resulting report.

        Returns:
            A populated ``EvaluationReport``.
        """
        ...
