"""Tests for QualityReportBuilder."""

from __future__ import annotations

from app.quality.reports.summary import QualityReportBuilder
from app.quality.scoring.models import QualityScore


def _score(overall: float, passed: bool) -> QualityScore:
    return QualityScore(
        extraction_score=overall, classification_score=overall, metadata_score=overall, overall_score=overall, passed=passed
    )


class TestQualityReportBuilder:
    def test_empty_input_returns_zeroed_report(self) -> None:
        report = QualityReportBuilder().build([])

        assert report.total == 0
        assert report.average_overall_score == 0.0

    def test_counts_pass_and_fail(self) -> None:
        scores = [_score(90.0, True), _score(30.0, False), _score(95.0, True)]

        report = QualityReportBuilder().build(scores)

        assert report.total == 3
        assert report.passed == 2
        assert report.failed == 1

    def test_computes_averages(self) -> None:
        scores = [_score(80.0, True), _score(60.0, False)]

        report = QualityReportBuilder().build(scores)

        assert report.average_overall_score == 70.0
        assert report.average_extraction_score == 70.0
