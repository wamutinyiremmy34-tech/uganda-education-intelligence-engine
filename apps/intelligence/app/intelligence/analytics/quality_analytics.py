"""
QualityAnalytics — thin wrapper over ``app.quality.reports.
QualityReportBuilder`` so callers of this engine have one consistent
entry point alongside ``KnowledgeRepositoryAnalytics``/
``CurriculumCoverageAnalyzer``/``StudentProgressAnalyzer``.

No new scoring logic: quality scores are computed entirely by
``app.quality`` (the Knowledge Acquisition Platform's own quality
assurance layer, see ``app/quality/README.md``) — this class only
aggregates already-computed ``QualityScore``s.
"""

from __future__ import annotations

from app.quality.reports.summary import QualityReportBuilder, QualitySummaryReport
from app.quality.scoring.models import QualityScore


class QualityAnalytics:
    def __init__(self, report_builder: QualityReportBuilder | None = None) -> None:
        self._builder = report_builder or QualityReportBuilder()

    def summarize(self, scores: list[QualityScore]) -> QualitySummaryReport:
        return self._builder.build(scores)
