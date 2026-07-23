"""
Contract tests for the evaluation framework's abstract base classes.

Each ABC must reject direct instantiation and must be satisfiable by a
minimal concrete stub — proving the contract is usable without requiring
any real (AI) scoring logic to exist yet.
"""

from __future__ import annotations

import pytest

from app.evaluation.benchmark.base import BaseBenchmarkRunner
from app.evaluation.benchmark.models import Benchmark, BenchmarkCase
from app.evaluation.metrics.base import BaseMetric
from app.evaluation.metrics.enums import MetricType
from app.evaluation.metrics.models import MetricResult
from app.evaluation.models import EvaluationInput
from app.evaluation.reports.base import BaseReportGenerator
from app.evaluation.reports.models import EvaluationRecord, EvaluationReport
from app.evaluation.rubrics.models import CriterionScore, Rubric, RubricCriterion, RubricScore
from app.evaluation.scorer.base import BaseScorer


class _StubMetric(BaseMetric):
    @property
    def metric_type(self) -> MetricType:
        return MetricType.COMPLETENESS

    async def evaluate(self, evaluation_input: EvaluationInput) -> MetricResult:
        return MetricResult(metric_type=self.metric_type, score=100.0)


class _StubScorer(BaseScorer):
    async def score(self, evaluation_input: EvaluationInput, rubric: Rubric) -> RubricScore:
        criterion = rubric.criteria[0]
        return RubricScore(
            rubric_code=rubric.code,
            overall_score=100.0,
            criterion_scores=[
                CriterionScore(
                    criterion_code=criterion.code,
                    metric_type=criterion.metric_type,
                    raw_score=100.0,
                    weight=criterion.weight,
                    weighted_score=100.0 * criterion.weight,
                )
            ],
        )


class _StubReportGenerator(BaseReportGenerator):
    def generate(self, records: list[EvaluationRecord], *, title: str) -> EvaluationReport:
        return EvaluationReport(title=title, records=records)


class _StubBenchmarkRunner(BaseBenchmarkRunner):
    async def run(self, benchmark: Benchmark, *, rubric: Rubric) -> EvaluationReport:
        return EvaluationReport(
            title=f"{benchmark.code} run",
            rubric_code=rubric.code,
            records=[EvaluationRecord(input_summary=c.prompt) for c in benchmark.cases],
        )


class TestBaseMetric:
    def test_cannot_instantiate_directly(self) -> None:
        with pytest.raises(TypeError):
            BaseMetric()  # type: ignore[abstract]

    async def test_stub_subclass_satisfies_the_contract(self) -> None:
        metric = _StubMetric()
        assert metric.metric_type == MetricType.COMPLETENESS
        result = await metric.evaluate(EvaluationInput(response_text="hi"))
        assert result.score == 100.0


class TestBaseScorer:
    def test_cannot_instantiate_directly(self) -> None:
        with pytest.raises(TypeError):
            BaseScorer()  # type: ignore[abstract]

    async def test_stub_subclass_satisfies_the_contract(self) -> None:
        rubric = Rubric(
            code="R1",
            name="Rubric",
            description="A rubric for testing.",
            criteria=[
                RubricCriterion(code="C1", description="Completeness check.", metric_type=MetricType.COMPLETENESS, weight=1.0)
            ],
        )
        scorer = _StubScorer()
        score = await scorer.score(EvaluationInput(response_text="hi"), rubric)
        assert score.overall_score == 100.0


class TestBaseReportGenerator:
    def test_cannot_instantiate_directly(self) -> None:
        with pytest.raises(TypeError):
            BaseReportGenerator()  # type: ignore[abstract]

    def test_stub_subclass_satisfies_the_contract(self) -> None:
        generator = _StubReportGenerator()
        report = generator.generate([EvaluationRecord(input_summary="case")], title="Report")
        assert report.title == "Report"
        assert report.record_count == 1


class TestBaseBenchmarkRunner:
    def test_cannot_instantiate_directly(self) -> None:
        with pytest.raises(TypeError):
            BaseBenchmarkRunner()  # type: ignore[abstract]

    async def test_stub_subclass_satisfies_the_contract(self) -> None:
        benchmark = Benchmark(
            code="B1",
            name="Benchmark",
            description="A benchmark for testing.",
            cases=[BenchmarkCase(case_id="c1", prompt="Explain fractions.")],
        )
        rubric = Rubric(
            code="R1",
            name="Rubric",
            description="A rubric for testing.",
            criteria=[
                RubricCriterion(code="C1", description="Completeness check.", metric_type=MetricType.COMPLETENESS, weight=1.0)
            ],
        )
        runner = _StubBenchmarkRunner()
        report = await runner.run(benchmark, rubric=rubric)
        assert report.record_count == 1
