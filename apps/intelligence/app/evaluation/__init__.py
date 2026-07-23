"""
app.evaluation — the UEIE Evaluation Framework.

Interfaces and data models for evaluating AI-generated responses against the
curriculum knowledge layer. This package defines contracts only — no metric,
scorer, or benchmark runner in here contains real scoring logic yet. See
``README.md`` for the full architecture and worked examples.

Layering (no circular imports)
-------------------------------
    models.py           EvaluationInput — shared by everything below
      │
      ├── metrics/       MetricType, MetricResult, BaseMetric
      ├── rubrics/        Rubric, RubricCriterion, RubricScore  (depends on metrics.enums)
      ├── scorer/          BaseScorer                            (depends on metrics + rubrics)
      ├── reports/          EvaluationReport, BaseReportGenerator (depends on metrics + rubrics)
      ├── benchmark/         Benchmark, BaseBenchmarkRunner       (depends on reports + rubrics)
      └── validators/         EvaluationValidator                (depends on all of the above)

Usage::

    from app.evaluation import EvaluationInput
    from app.evaluation.metrics import MetricType, MetricResult, BaseMetric
    from app.evaluation.rubrics import Rubric, RubricCriterion, RubricScore
"""

from app.evaluation.models import EvaluationInput

__all__ = ["EvaluationInput"]
