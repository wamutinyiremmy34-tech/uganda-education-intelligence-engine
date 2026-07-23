"""Tests for TutorResponseEvaluator — the "evaluate response" step."""

from __future__ import annotations

from app.ai.skills.tutor.services.evaluator import RUBRIC_CODE, TutorResponseEvaluator
from app.evaluation.metrics.enums import MetricType
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.retrieval.models.models import RetrievedItem


class TestTutorResponseEvaluator:
    def test_no_retrieved_ckos_yields_zero_groundedness(self) -> None:
        score = TutorResponseEvaluator().evaluate(
            answer="Some answer with plenty of words to satisfy completeness " * 5,
            retrieved_ckos=[],
        )

        groundedness = next(c for c in score.criterion_scores if c.metric_type == MetricType.GROUNDEDNESS)
        assert groundedness.raw_score == 0.0

    def test_answer_mentioning_key_terms_is_grounded(
        self, sample_cko_for_ai_tests: CanonicalKnowledgeObject
    ) -> None:
        key_term = sample_cko_for_ai_tests.knowledge_content[0].key_terms[0]
        item = RetrievedItem(cko=sample_cko_for_ai_tests, score=0.9, rank=1)

        score = TutorResponseEvaluator().evaluate(
            answer=f"This explanation directly uses the term {key_term} to teach the concept.",
            retrieved_ckos=[item],
        )

        groundedness = next(c for c in score.criterion_scores if c.metric_type == MetricType.GROUNDEDNESS)
        assert groundedness.raw_score == 100.0

    def test_answer_not_mentioning_any_key_terms_is_ungrounded(
        self, sample_cko_for_ai_tests: CanonicalKnowledgeObject
    ) -> None:
        item = RetrievedItem(cko=sample_cko_for_ai_tests, score=0.9, rank=1)

        score = TutorResponseEvaluator().evaluate(
            answer="Completely unrelated words about something else entirely.",
            retrieved_ckos=[item],
        )

        groundedness = next(c for c in score.criterion_scores if c.metric_type == MetricType.GROUNDEDNESS)
        assert groundedness.raw_score == 0.0

    def test_empty_answer_has_zero_completeness(self) -> None:
        score = TutorResponseEvaluator().evaluate(answer="", retrieved_ckos=[])

        completeness = next(c for c in score.criterion_scores if c.metric_type == MetricType.COMPLETENESS)
        assert completeness.raw_score == 0.0

    def test_long_answer_reaches_full_completeness(self) -> None:
        score = TutorResponseEvaluator().evaluate(answer=" ".join(["word"] * 100), retrieved_ckos=[])

        completeness = next(c for c in score.criterion_scores if c.metric_type == MetricType.COMPLETENESS)
        assert completeness.raw_score == 100.0

    def test_overall_score_is_within_bounds_and_uses_the_rubric_code(self) -> None:
        score = TutorResponseEvaluator().evaluate(answer="A reasonably long test answer here.", retrieved_ckos=[])

        assert score.rubric_code == RUBRIC_CODE
        assert 0.0 <= score.overall_score <= 100.0
        assert len(score.criterion_scores) == 2

    def test_passed_reflects_the_threshold(
        self, sample_cko_for_ai_tests: CanonicalKnowledgeObject
    ) -> None:
        key_term = sample_cko_for_ai_tests.knowledge_content[0].key_terms[0]
        item = RetrievedItem(cko=sample_cko_for_ai_tests, score=0.9, rank=1)

        strong = TutorResponseEvaluator().evaluate(
            answer=f"{key_term} " * 60,
            retrieved_ckos=[item],
        )
        weak = TutorResponseEvaluator().evaluate(answer="", retrieved_ckos=[])

        assert strong.passed is True
        assert weak.passed is False
