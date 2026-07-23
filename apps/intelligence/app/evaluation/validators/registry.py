"""
EvaluationValidator — collects and runs the standalone rules in ``rules.py``
against each of the evaluation framework's root models, gathering every
violation before raising (mirroring ``app.knowledge.validators.registry.CKOValidator``).

Split into one rule list per target model (``EvaluationInput``, ``Rubric``,
``Benchmark``, ``EvaluationReport``) rather than one combined list, because
— unlike the knowledge layer, which validates a single root
``CanonicalKnowledgeObject`` — the evaluation framework has several
independent root models with no natural single entry point.
"""

from __future__ import annotations

from collections.abc import Callable

from app.evaluation.benchmark.models import Benchmark
from app.evaluation.models import EvaluationInput
from app.evaluation.reports.models import EvaluationReport
from app.evaluation.rubrics.models import Rubric
from app.evaluation.validators import rules

InputRule = Callable[[EvaluationInput], None]
RubricRule = Callable[[Rubric], None]
BenchmarkRule = Callable[[Benchmark], None]
ReportRule = Callable[[EvaluationReport], None]


class EvaluationValidator:
    """
    Stateless validator that runs the registered rule set for whichever
    evaluation-framework model is being checked.

    Usage::

        errors = EvaluationValidator.validate_rubric(rubric)         # list[str]
        EvaluationValidator.validate_rubric_or_raise(rubric)         # raises ValueError

    ``validate_input`` intentionally does **not** include
    ``validate_evaluation_input_has_source_ckos_for_grounding`` by default —
    not every evaluation is curriculum-grounded (e.g. a pure style check
    would not need source CKOs). Callers that need that check call it via
    ``rules.validate_evaluation_input_has_source_ckos_for_grounding``
    directly, or pass ``require_grounding=True``.
    """

    _INPUT_RULES: list[InputRule] = [
        rules.validate_evaluation_input_has_response_text,
    ]

    _RUBRIC_RULES: list[RubricRule] = [
        rules.validate_rubric_criteria_weights_sum_to_one,
    ]

    _BENCHMARK_RULES: list[BenchmarkRule] = [
        rules.validate_benchmark_case_ids_unique,
    ]

    _REPORT_RULES: list[ReportRule] = [
        rules.validate_report_records_reference_the_report_rubric,
    ]

    # ── EvaluationInput ──────────────────────────────────────────────────────

    @classmethod
    def validate_input(
        cls, evaluation_input: EvaluationInput, *, require_grounding: bool = False
    ) -> list[str]:
        rule_set: list[InputRule] = list(cls._INPUT_RULES)
        if require_grounding:
            rule_set.append(rules.validate_evaluation_input_has_source_ckos_for_grounding)
        return cls._run(rule_set, evaluation_input)

    @classmethod
    def validate_input_or_raise(
        cls, evaluation_input: EvaluationInput, *, require_grounding: bool = False
    ) -> None:
        cls._raise_if_any(
            cls.validate_input(evaluation_input, require_grounding=require_grounding),
            label=f"EvaluationInput (capability={evaluation_input.capability!r})",
        )

    # ── Rubric ───────────────────────────────────────────────────────────────

    @classmethod
    def validate_rubric(cls, rubric: Rubric) -> list[str]:
        return cls._run(cls._RUBRIC_RULES, rubric)

    @classmethod
    def validate_rubric_or_raise(cls, rubric: Rubric) -> None:
        cls._raise_if_any(cls.validate_rubric(rubric), label=f"Rubric '{rubric.code}'")

    # ── Benchmark ────────────────────────────────────────────────────────────

    @classmethod
    def validate_benchmark(cls, benchmark: Benchmark) -> list[str]:
        return cls._run(cls._BENCHMARK_RULES, benchmark)

    @classmethod
    def validate_benchmark_or_raise(cls, benchmark: Benchmark) -> None:
        cls._raise_if_any(cls.validate_benchmark(benchmark), label=f"Benchmark '{benchmark.code}'")

    # ── EvaluationReport ─────────────────────────────────────────────────────

    @classmethod
    def validate_report(cls, report: EvaluationReport) -> list[str]:
        return cls._run(cls._REPORT_RULES, report)

    @classmethod
    def validate_report_or_raise(cls, report: EvaluationReport) -> None:
        cls._raise_if_any(cls.validate_report(report), label=f"EvaluationReport '{report.report_id}'")

    # ── Internals ────────────────────────────────────────────────────────────

    @staticmethod
    def _run(rule_set: list[Callable[..., None]], target: object) -> list[str]:
        errors: list[str] = []
        for rule in rule_set:
            try:
                rule(target)
            except ValueError as exc:
                errors.append(str(exc))
        return errors

    @staticmethod
    def _raise_if_any(errors: list[str], *, label: str) -> None:
        if errors:
            bullet_list = "\n".join(f"  • {e}" for e in errors)
            raise ValueError(f"{label} failed validation ({len(errors)} error(s)):\n{bullet_list}")
