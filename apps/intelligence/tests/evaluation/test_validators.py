"""
Tests for app.evaluation.validators — EvaluationValidator's collect-all
behaviour across each of the framework's root models.
"""

from __future__ import annotations

import pytest

from app.evaluation.benchmark.models import Benchmark, BenchmarkCase
from app.evaluation.metrics.enums import MetricType
from app.evaluation.models import EvaluationInput
from app.evaluation.reports.models import EvaluationRecord, EvaluationReport
from app.evaluation.rubrics.models import CriterionScore, Rubric, RubricCriterion, RubricScore
from app.evaluation.validators.registry import EvaluationValidator
from app.evaluation.validators.rules import (
    validate_benchmark_cases_reference_a_rubric,
    validate_evaluation_input_has_source_ckos_for_grounding,
    validate_rubric_covers_metric_type,
)
from app.knowledge.schemas.cko import CanonicalKnowledgeObject


def _rubric() -> Rubric:
    return Rubric(
        code="R1",
        name="Rubric",
        description="A rubric for testing.",
        criteria=[
            RubricCriterion(code="C1", description="Grounded", metric_type=MetricType.GROUNDEDNESS, weight=1.0)
        ],
    )


class TestValidateInput:
    def test_valid_input_has_no_errors(self) -> None:
        evaluation_input = EvaluationInput(response_text="Some response text.")
        assert EvaluationValidator.validate_input(evaluation_input) == []

    def test_require_grounding_flags_missing_source_ckos(self) -> None:
        evaluation_input = EvaluationInput(response_text="Some response text.")
        errors = EvaluationValidator.validate_input(evaluation_input, require_grounding=True)
        assert any("source_ckos" in e for e in errors)

    def test_require_grounding_off_by_default(self) -> None:
        evaluation_input = EvaluationInput(response_text="Some response text.")
        assert EvaluationValidator.validate_input(evaluation_input) == []

    def test_validate_input_or_raise_raises_on_failure(self) -> None:
        evaluation_input = EvaluationInput(response_text="Some response text.")
        with pytest.raises(ValueError, match="EvaluationInput"):
            EvaluationValidator.validate_input_or_raise(evaluation_input, require_grounding=True)

    def test_standalone_grounding_rule_passes_with_source_ckos(
        self, source_cko: CanonicalKnowledgeObject
    ) -> None:
        evaluation_input = EvaluationInput(response_text="Some response text.", source_ckos=[source_cko])
        validate_evaluation_input_has_source_ckos_for_grounding(evaluation_input)  # should not raise


class TestValidateRubric:
    def test_valid_rubric_has_no_errors(self) -> None:
        assert EvaluationValidator.validate_rubric(_rubric()) == []

    def test_validate_rubric_or_raise_does_not_raise_for_valid_rubric(self) -> None:
        EvaluationValidator.validate_rubric_or_raise(_rubric())

    def test_covers_metric_type_rule_detects_gap(self) -> None:
        with pytest.raises(ValueError, match="has no criterion"):
            validate_rubric_covers_metric_type(_rubric(), MetricType.FACTUAL_CONSISTENCY)

    def test_covers_metric_type_rule_passes_when_present(self) -> None:
        validate_rubric_covers_metric_type(_rubric(), MetricType.GROUNDEDNESS)  # should not raise


class TestValidateBenchmark:
    def test_valid_benchmark_has_no_errors(self) -> None:
        benchmark = Benchmark(
            code="B1",
            name="Benchmark",
            description="A benchmark for testing.",
            cases=[BenchmarkCase(case_id="c1", prompt="Explain fractions.")],
        )
        assert EvaluationValidator.validate_benchmark(benchmark) == []

    def test_cases_reference_a_rubric_rule_flags_missing_rubric_code(self) -> None:
        benchmark = Benchmark(
            code="B1",
            name="Benchmark",
            description="A benchmark for testing.",
            cases=[BenchmarkCase(case_id="c1", prompt="Explain fractions.")],
        )
        with pytest.raises(ValueError, match="no rubric_code"):
            validate_benchmark_cases_reference_a_rubric(benchmark)

    def test_cases_reference_a_rubric_rule_passes_when_set(self) -> None:
        benchmark = Benchmark(
            code="B1",
            name="Benchmark",
            description="A benchmark for testing.",
            cases=[BenchmarkCase(case_id="c1", prompt="Explain fractions.", rubric_code="R1")],
        )
        validate_benchmark_cases_reference_a_rubric(benchmark)  # should not raise


class TestValidateReport:
    def test_report_with_no_rubric_code_set_is_always_valid(self) -> None:
        report = EvaluationReport(title="Report")
        assert EvaluationValidator.validate_report(report) == []

    def test_mismatched_rubric_on_a_record_is_flagged(self) -> None:
        mismatched_score = RubricScore(
            rubric_code="OTHER-RUBRIC",
            overall_score=50.0,
            criterion_scores=[
                CriterionScore(
                    criterion_code="C1",
                    metric_type=MetricType.GROUNDEDNESS,
                    raw_score=50.0,
                    weight=1.0,
                    weighted_score=50.0,
                )
            ],
        )
        report = EvaluationReport(
            title="Report",
            rubric_code="R1",
            records=[EvaluationRecord(input_summary="case", rubric_score=mismatched_score)],
        )
        errors = EvaluationValidator.validate_report(report)
        assert errors and "different rubric" in errors[0]

    def test_validate_report_or_raise_raises_on_mismatch(self) -> None:
        mismatched_score = RubricScore(
            rubric_code="OTHER-RUBRIC",
            overall_score=50.0,
            criterion_scores=[
                CriterionScore(
                    criterion_code="C1",
                    metric_type=MetricType.GROUNDEDNESS,
                    raw_score=50.0,
                    weight=1.0,
                    weighted_score=50.0,
                )
            ],
        )
        report = EvaluationReport(
            title="Report",
            rubric_code="R1",
            records=[EvaluationRecord(input_summary="case", rubric_score=mismatched_score)],
        )
        with pytest.raises(ValueError, match="EvaluationReport"):
            EvaluationValidator.validate_report_or_raise(report)
