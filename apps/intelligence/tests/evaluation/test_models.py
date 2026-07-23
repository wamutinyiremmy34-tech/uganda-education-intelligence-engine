"""
Tests for the evaluation framework's data models: EvaluationInput, metrics,
rubrics, reports, and benchmark models. No metric/scorer logic exists yet —
these tests are purely about model construction, validation, and the small
set of convenience properties defined directly on the models.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.evaluation.benchmark.models import Benchmark, BenchmarkCase
from app.evaluation.metrics.enums import MetricType
from app.evaluation.metrics.models import MetricResult
from app.evaluation.models import EvaluationInput
from app.evaluation.reports.models import (
    EvaluationRecord,
    EvaluationReport,
    EvaluationReportStatus,
)
from app.evaluation.rubrics.models import CriterionScore, Rubric, RubricCriterion, RubricScore

# ═══════════════════════════════════════════════════════════════════════════════
# EvaluationInput
# ═══════════════════════════════════════════════════════════════════════════════


class TestEvaluationInput:
    def test_minimal_construction(self) -> None:
        evaluation_input = EvaluationInput(response_text="A fraction is a part of a whole.")
        assert evaluation_input.prompt is None
        assert evaluation_input.source_ckos == []
        assert evaluation_input.metadata == {}

    def test_blank_response_text_rejected(self) -> None:
        with pytest.raises(ValidationError):
            EvaluationInput(response_text="   ")


# ═══════════════════════════════════════════════════════════════════════════════
# MetricResult
# ═══════════════════════════════════════════════════════════════════════════════


class TestMetricResult:
    def test_minimal_construction(self) -> None:
        result = MetricResult(metric_type=MetricType.GROUNDEDNESS, score=72.5)
        assert result.max_score == 100.0
        assert result.passed is None
        assert result.evidence == []

    @pytest.mark.parametrize("score", [-1.0, 100.1])
    def test_score_out_of_bounds_rejected(self, score: float) -> None:
        with pytest.raises(ValidationError):
            MetricResult(metric_type=MetricType.COMPLETENESS, score=score)

    def test_is_frozen(self) -> None:
        result = MetricResult(metric_type=MetricType.COMPLETENESS, score=50.0)
        with pytest.raises(ValidationError):
            result.score = 60.0  # type: ignore[misc]


# ═══════════════════════════════════════════════════════════════════════════════
# Rubric / RubricCriterion
# ═══════════════════════════════════════════════════════════════════════════════


def _criterion(code: str, metric_type: MetricType, weight: float) -> RubricCriterion:
    return RubricCriterion(code=code, description="A criterion description.", metric_type=metric_type, weight=weight)


class TestRubric:
    def test_valid_rubric_with_weights_summing_to_one(self) -> None:
        rubric = Rubric(
            code="R1",
            name="Test Rubric",
            description="A rubric for testing.",
            criteria=[
                _criterion("C1", MetricType.CURRICULUM_ALIGNMENT, 0.4),
                _criterion("C2", MetricType.GROUNDEDNESS, 0.6),
            ],
        )
        assert rubric.metric_types == [MetricType.CURRICULUM_ALIGNMENT, MetricType.GROUNDEDNESS]

    def test_weights_not_summing_to_one_rejected(self) -> None:
        with pytest.raises(ValidationError, match="must sum to 1.0"):
            Rubric(
                code="R1",
                name="Test Rubric",
                description="A rubric for testing.",
                criteria=[_criterion("C1", MetricType.COMPLETENESS, 0.5)],
            )

    def test_duplicate_criterion_codes_rejected(self) -> None:
        with pytest.raises(ValidationError, match="Duplicate"):
            Rubric(
                code="R1",
                name="Test Rubric",
                description="A rubric for testing.",
                criteria=[
                    _criterion("C1", MetricType.COMPLETENESS, 0.5),
                    _criterion("C1", MetricType.GROUNDEDNESS, 0.5),
                ],
            )

    def test_requires_at_least_one_criterion(self) -> None:
        with pytest.raises(ValidationError):
            Rubric(code="R1", name="Test Rubric", description="A rubric for testing.", criteria=[])

    def test_criterion_for_returns_none_when_absent(self) -> None:
        rubric = Rubric(
            code="R1",
            name="Test Rubric",
            description="A rubric for testing.",
            criteria=[_criterion("C1", MetricType.COMPLETENESS, 1.0)],
        )
        assert rubric.criterion_for(MetricType.GROUNDEDNESS) is None
        assert rubric.criterion_for(MetricType.COMPLETENESS) is not None


class TestRubricScore:
    def test_construction(self) -> None:
        score = RubricScore(
            rubric_code="R1",
            overall_score=82.0,
            criterion_scores=[
                CriterionScore(
                    criterion_code="C1",
                    metric_type=MetricType.COMPLETENESS,
                    raw_score=82.0,
                    weight=1.0,
                    weighted_score=82.0,
                )
            ],
        )
        assert score.passed is None
        assert score.scored_at is not None

    def test_requires_at_least_one_criterion_score(self) -> None:
        with pytest.raises(ValidationError):
            RubricScore(rubric_code="R1", overall_score=50.0, criterion_scores=[])


# ═══════════════════════════════════════════════════════════════════════════════
# EvaluationReport / EvaluationRecord
# ═══════════════════════════════════════════════════════════════════════════════


def _rubric_score(overall: float, passed: bool | None) -> RubricScore:
    return RubricScore(
        rubric_code="R1",
        overall_score=overall,
        passed=passed,
        criterion_scores=[
            CriterionScore(
                criterion_code="C1",
                metric_type=MetricType.COMPLETENESS,
                raw_score=overall,
                weight=1.0,
                weighted_score=overall,
            )
        ],
    )


class TestEvaluationReport:
    def test_defaults(self) -> None:
        report = EvaluationReport(title="Empty report")
        assert report.status == EvaluationReportStatus.PENDING
        assert report.record_count == 0
        assert report.average_score is None
        assert report.pass_rate is None

    def test_average_score_across_scored_records(self) -> None:
        report = EvaluationReport(
            title="Report",
            records=[
                EvaluationRecord(input_summary="case 1", rubric_score=_rubric_score(80.0, True)),
                EvaluationRecord(input_summary="case 2", rubric_score=_rubric_score(60.0, False)),
            ],
        )
        assert report.average_score == 70.0
        assert report.pass_rate == 0.5

    def test_unscored_records_are_excluded_from_averages(self) -> None:
        report = EvaluationReport(
            title="Report",
            records=[
                EvaluationRecord(input_summary="scored", rubric_score=_rubric_score(100.0, True)),
                EvaluationRecord(input_summary="unscored"),
            ],
        )
        assert report.record_count == 2
        assert len(report.scored_records) == 1
        assert report.average_score == 100.0

    def test_pass_rate_none_when_no_verdicts_set(self) -> None:
        report = EvaluationReport(
            title="Report",
            records=[EvaluationRecord(input_summary="case", rubric_score=_rubric_score(80.0, None))],
        )
        assert report.pass_rate is None


# ═══════════════════════════════════════════════════════════════════════════════
# Benchmark / BenchmarkCase
# ═══════════════════════════════════════════════════════════════════════════════


class TestBenchmark:
    def test_valid_construction(self) -> None:
        benchmark = Benchmark(
            code="B1",
            name="Smoke Test",
            description="A small smoke-test benchmark.",
            cases=[BenchmarkCase(case_id="case-1", prompt="Explain fractions.")],
        )
        assert benchmark.case_count == 1

    def test_duplicate_case_ids_rejected(self) -> None:
        with pytest.raises(ValidationError, match="Duplicate"):
            Benchmark(
                code="B1",
                name="Smoke Test",
                description="A small smoke-test benchmark.",
                cases=[
                    BenchmarkCase(case_id="case-1", prompt="Prompt one."),
                    BenchmarkCase(case_id="case-1", prompt="Prompt two."),
                ],
            )

    def test_requires_at_least_one_case(self) -> None:
        with pytest.raises(ValidationError):
            Benchmark(code="B1", name="Empty", description="No cases.", cases=[])

    def test_case_expected_response_is_optional(self) -> None:
        case = BenchmarkCase(case_id="case-1", prompt="Explain fractions.")
        assert case.expected_response is None
