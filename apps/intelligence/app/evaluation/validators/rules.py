"""
Standalone validation rules for the evaluation framework's own data models.

These are deterministic, rule-based structural checks — not AI logic — in
the same spirit as ``app.knowledge.validators.rules``. They validate the
*shape* of evaluation inputs, rubrics, benchmarks, and reports (e.g. "does
this rubric have a criterion for every metric a case needs"), never the
*content* of a generated response — that judgement is exactly what the
not-yet-implemented metrics/scorer will eventually provide.

Each rule follows the same contract used throughout the knowledge layer:
    def rule_name(target) -> None
    Raises ``ValueError`` with a descriptive message on failure.
    Returns ``None`` on success.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from app.evaluation.metrics.enums import MetricType

if TYPE_CHECKING:
    from app.evaluation.benchmark.models import Benchmark
    from app.evaluation.models import EvaluationInput
    from app.evaluation.reports.models import EvaluationReport
    from app.evaluation.rubrics.models import Rubric


# ── EvaluationInput rules ───────────────────────────────────────────────────


def validate_evaluation_input_has_response_text(evaluation_input: EvaluationInput) -> None:
    """Raise if the response text being evaluated is blank."""
    if not evaluation_input.response_text.strip():
        raise ValueError("EvaluationInput.response_text must not be blank.")


def validate_evaluation_input_has_source_ckos_for_grounding(
    evaluation_input: EvaluationInput,
) -> None:
    """
    Raise if no source CKOs are attached.

    Curriculum-alignment / groundedness / factual-consistency metrics all
    need at least one CKO to check against; catching a missing reference
    here — before any metric runs — gives a clearer error than each metric
    independently discovering it has nothing to compare against.
    """
    if not evaluation_input.source_ckos:
        raise ValueError(
            "EvaluationInput.source_ckos is empty — curriculum-grounded "
            "metrics have nothing to evaluate against."
        )


# ── Rubric rules ────────────────────────────────────────────────────────────


def validate_rubric_criteria_weights_sum_to_one(rubric: Rubric) -> None:
    """
    Raise if a rubric's criteria weights do not sum to 1.0.

    Mirrors the check already enforced by ``Rubric``'s own
    ``model_validator``, exposed standalone so callers assembling criteria
    dynamically can validate before constructing the (frozen) model.
    """
    total = sum(c.weight for c in rubric.criteria)
    if abs(total - 1.0) > 1e-6:
        raise ValueError(
            f"Rubric '{rubric.code}' criteria weights sum to {total}, expected 1.0."
        )


def validate_rubric_covers_metric_type(rubric: Rubric, metric_type: MetricType) -> None:
    """Raise if *rubric* has no criterion scored from *metric_type*."""
    if rubric.criterion_for(metric_type) is None:
        raise ValueError(
            f"Rubric '{rubric.code}' has no criterion for metric type '{metric_type}'."
        )


# ── Benchmark rules ─────────────────────────────────────────────────────────


def validate_benchmark_case_ids_unique(benchmark: Benchmark) -> None:
    """
    Raise if a benchmark has duplicate case_ids.

    Mirrors the check already enforced by ``Benchmark``'s own
    ``field_validator``; exposed standalone for the same reason as
    ``validate_rubric_criteria_weights_sum_to_one`` above.
    """
    ids = [c.case_id for c in benchmark.cases]
    if len(ids) != len(set(ids)):
        duplicates = {i for i in ids if ids.count(i) > 1}
        raise ValueError(f"Benchmark '{benchmark.code}' has duplicate case_ids: {sorted(duplicates)}.")


def validate_benchmark_cases_reference_a_rubric(benchmark: Benchmark) -> None:
    """
    Raise if any case in the benchmark declares no ``rubric_code`` at all.

    A case may rely on a rubric supplied by the runner instead of one fixed
    on the case itself — this rule is opt-in (call it only when your
    benchmark is meant to be fully self-scoring) rather than part of
    ``Benchmark``'s own model validation.
    """
    missing = [c.case_id for c in benchmark.cases if c.rubric_code is None]
    if missing:
        raise ValueError(
            f"Benchmark '{benchmark.code}' has cases with no rubric_code set: {missing}."
        )


# ── Report rules ────────────────────────────────────────────────────────────


def validate_report_records_reference_the_report_rubric(report: EvaluationReport) -> None:
    """
    Raise if any scored record's rubric differs from ``report.rubric_code``.

    Only meaningful when ``report.rubric_code`` is set — a report that
    intentionally mixes rubrics leaves it ``None`` and this rule is a no-op.
    """
    if report.rubric_code is None:
        return
    mismatched = [
        r.record_id
        for r in report.records
        if r.rubric_score is not None and r.rubric_score.rubric_code != report.rubric_code
    ]
    if mismatched:
        raise ValueError(
            f"EvaluationReport '{report.report_id}' has records scored "
            f"against a different rubric than report.rubric_code "
            f"('{report.rubric_code}'): {mismatched}."
        )
