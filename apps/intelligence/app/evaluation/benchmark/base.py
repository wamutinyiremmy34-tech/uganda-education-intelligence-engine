"""
BaseBenchmarkRunner — abstract contract for executing a Benchmark and
producing an EvaluationReport.

No implementation exists yet. A concrete runner will eventually, for each
``BenchmarkCase``: obtain a response (from a live engine call or a recorded
transcript), score it via a ``BaseScorer``, and assemble the results into an
``EvaluationReport`` via a ``BaseReportGenerator``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.evaluation.benchmark.models import Benchmark
from app.evaluation.reports.models import EvaluationReport
from app.evaluation.rubrics.models import Rubric


class BaseBenchmarkRunner(ABC):
    """Abstract base class for benchmark runners."""

    @abstractmethod
    async def run(self, benchmark: Benchmark, *, rubric: Rubric) -> EvaluationReport:
        """
        Execute every case in *benchmark*, scoring each against *rubric*.

        Args:
            benchmark: The named case collection to run.
            rubric: The rubric to score each case's response with.

        Returns:
            An ``EvaluationReport`` covering every case in the benchmark.
        """
        ...
