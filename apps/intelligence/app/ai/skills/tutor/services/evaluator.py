"""
TutorResponseEvaluator — deterministic, rule-based quality scoring for a
tutor response ("Evaluate response" in the flow).

This is not an LLM call, and it is not a full ``app.evaluation``
``BaseScorer``/``Rubric`` wiring — no concrete ``BaseMetric`` or
``BaseScorer`` exists anywhere in the codebase yet (see
``app/evaluation``'s own README: architecture only, no scoring logic).
Building the framework's first real rubric wiring is out of scope for
this skill.

Instead, this evaluator reuses ``app.evaluation``'s own
``MetricType``/``CriterionScore``/``RubricScore`` *shapes* directly, so
the Tutor Skill's evaluation step is structurally consistent with the
wider Evaluation Framework rather than inventing a parallel, incompatible
result type — while the scoring itself stays simple, deterministic, and
scoped entirely to this skill.
"""

from __future__ import annotations

from app.evaluation.metrics.enums import MetricType
from app.evaluation.rubrics.models import CriterionScore, RubricScore
from app.retrieval.models.models import RetrievedItem

RUBRIC_CODE = "tutor-response-v1"
_GROUNDEDNESS_WEIGHT = 0.6
_COMPLETENESS_WEIGHT = 0.4
_PASS_THRESHOLD = 60.0
_COMPLETENESS_WORD_TARGET = 40.0


class TutorResponseEvaluator:
    """Scores a tutor answer on groundedness (vs. retrieved CKOs) and completeness."""

    def evaluate(self, *, answer: str, retrieved_ckos: list[RetrievedItem]) -> RubricScore:
        groundedness = self._groundedness(answer, retrieved_ckos)
        completeness = self._completeness(answer)

        criterion_scores = [
            CriterionScore(
                criterion_code="C1",
                metric_type=MetricType.GROUNDEDNESS,
                raw_score=groundedness,
                weight=_GROUNDEDNESS_WEIGHT,
                weighted_score=groundedness * _GROUNDEDNESS_WEIGHT,
            ),
            CriterionScore(
                criterion_code="C2",
                metric_type=MetricType.COMPLETENESS,
                raw_score=completeness,
                weight=_COMPLETENESS_WEIGHT,
                weighted_score=completeness * _COMPLETENESS_WEIGHT,
            ),
        ]
        overall_score = sum(c.weighted_score for c in criterion_scores)

        return RubricScore(
            rubric_code=RUBRIC_CODE,
            overall_score=overall_score,
            criterion_scores=criterion_scores,
            passed=overall_score >= _PASS_THRESHOLD,
        )

    @staticmethod
    def _groundedness(answer: str, retrieved_ckos: list[RetrievedItem]) -> float:
        """
        Fraction (0-100) of retrieved CKOs whose key terms are mentioned
        anywhere in the answer. No CKOs retrieved -> 0: an answer cannot be
        considered grounded in curriculum content that was never found.
        """
        if not retrieved_ckos:
            return 0.0

        lowered_answer = answer.lower()
        grounded_count = 0
        for item in retrieved_ckos:
            key_terms = (term.lower() for block in item.cko.knowledge_content for term in block.key_terms)
            if any(term in lowered_answer for term in key_terms):
                grounded_count += 1

        return (grounded_count / len(retrieved_ckos)) * 100.0

    @staticmethod
    def _completeness(answer: str) -> float:
        """A simple length heuristic: a near-empty answer cannot be a complete explanation."""
        word_count = len(answer.split())
        return min(100.0, (word_count / _COMPLETENESS_WORD_TARGET) * 100.0)
