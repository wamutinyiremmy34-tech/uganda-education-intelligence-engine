"""
Tests for CBTService — generation and marking, using a real AIOrchestrator
(cheap, deterministic, no I/O — never mocked, exactly like the Tutor
Skill's own tests) plus FakeRetrievalProvider (the one collaborator with
real I/O, mocked per this codebase's established convention).
"""

from __future__ import annotations

import random

import pytest

from app.ai.orchestrator.orchestrator import AIOrchestrator
from app.ai.skills.cbt.models.models import CBTAnswer, CBTRequest, CBTSubmission
from app.ai.skills.cbt.services.cbt_service import CBTService
from app.ai.skills.cbt.services.exceptions import (
    CBTGenerationError,
    CBTNotFoundError,
    CBTRetrievalError,
)
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.schemas.enums import AssessmentItemType, SubjectArea
from app.retrieval.models.models import RetrievedItem
from tests.ai.skills.tutor.conftest import FakeRetrievalProvider


def _service(
    retrieval: FakeRetrievalProvider, mathematics_cko: CanonicalKnowledgeObject, *, seed: int = 42
) -> CBTService:
    retrieval._items = [RetrievedItem(cko=mathematics_cko, score=0.9, rank=1)]
    return CBTService(AIOrchestrator(), retrieval, rng=random.Random(seed))


class TestGenerate:
    def test_generates_questions_without_leaking_answers(
        self, fake_retrieval_provider: FakeRetrievalProvider, mathematics_cko_with_assessment_items: CanonicalKnowledgeObject
    ) -> None:
        service = _service(fake_retrieval_provider, mathematics_cko_with_assessment_items)

        response = service.generate(CBTRequest(subject_area=SubjectArea.MATHEMATICS, num_questions=3))

        assert len(response.questions) == 3
        assert response.total_marks == sum(q.marks for q in response.questions)
        for question in response.questions:
            assert not hasattr(question, "correct_answer")

    def test_retrieval_is_never_bypassed(
        self, fake_retrieval_provider: FakeRetrievalProvider, mathematics_cko_with_assessment_items: CanonicalKnowledgeObject
    ) -> None:
        service = _service(fake_retrieval_provider, mathematics_cko_with_assessment_items)

        service.generate(CBTRequest(subject_area=SubjectArea.MATHEMATICS))

        assert len(fake_retrieval_provider.received_queries) == 1

    def test_respects_num_questions_when_pool_is_larger(
        self, fake_retrieval_provider: FakeRetrievalProvider, mathematics_cko_with_assessment_items: CanonicalKnowledgeObject
    ) -> None:
        service = _service(fake_retrieval_provider, mathematics_cko_with_assessment_items)

        response = service.generate(CBTRequest(subject_area=SubjectArea.MATHEMATICS, num_questions=2))

        assert len(response.questions) == 2

    def test_returns_full_pool_when_requested_count_exceeds_it(
        self, fake_retrieval_provider: FakeRetrievalProvider, mathematics_cko_with_assessment_items: CanonicalKnowledgeObject
    ) -> None:
        service = _service(fake_retrieval_provider, mathematics_cko_with_assessment_items)

        response = service.generate(CBTRequest(subject_area=SubjectArea.MATHEMATICS, num_questions=50))

        assert len(response.questions) == len(mathematics_cko_with_assessment_items.assessment_items)

    def test_filters_by_question_type(
        self, fake_retrieval_provider: FakeRetrievalProvider, mathematics_cko_with_assessment_items: CanonicalKnowledgeObject
    ) -> None:
        service = _service(fake_retrieval_provider, mathematics_cko_with_assessment_items)

        response = service.generate(
            CBTRequest(
                subject_area=SubjectArea.MATHEMATICS,
                num_questions=50,
                question_types=[AssessmentItemType.TRUE_FALSE],
            )
        )

        assert response.questions
        assert all(q.item_type == AssessmentItemType.TRUE_FALSE for q in response.questions)

    def test_filters_by_difficulty(
        self, fake_retrieval_provider: FakeRetrievalProvider, mathematics_cko_with_assessment_items: CanonicalKnowledgeObject
    ) -> None:
        target_difficulty = mathematics_cko_with_assessment_items.assessment_items[0].difficulty
        service = _service(fake_retrieval_provider, mathematics_cko_with_assessment_items)

        response = service.generate(
            CBTRequest(subject_area=SubjectArea.MATHEMATICS, num_questions=50, difficulty=target_difficulty)
        )

        assert response.questions
        assert all(q.difficulty == target_difficulty for q in response.questions)

    def test_raises_when_no_items_match_the_filter(
        self, fake_retrieval_provider: FakeRetrievalProvider, mathematics_cko_with_assessment_items: CanonicalKnowledgeObject
    ) -> None:
        service = _service(fake_retrieval_provider, mathematics_cko_with_assessment_items)

        with pytest.raises(CBTGenerationError):
            service.generate(
                CBTRequest(
                    subject_area=SubjectArea.MATHEMATICS,
                    question_types=[AssessmentItemType.DIAGRAM_LABELLING],
                )
            )

    def test_raises_when_nothing_is_retrieved(self, fake_retrieval_provider: FakeRetrievalProvider) -> None:
        service = CBTService(AIOrchestrator(), fake_retrieval_provider)

        with pytest.raises(CBTGenerationError):
            service.generate(CBTRequest(subject_area=SubjectArea.MATHEMATICS))

    def test_retrieval_failure_is_wrapped(
        self, fake_retrieval_provider: FakeRetrievalProvider, mathematics_cko_with_assessment_items: CanonicalKnowledgeObject
    ) -> None:
        service = _service(fake_retrieval_provider, mathematics_cko_with_assessment_items)
        fake_retrieval_provider.raise_error = RuntimeError("vector store unavailable")

        with pytest.raises(CBTRetrievalError):
            service.generate(CBTRequest(subject_area=SubjectArea.MATHEMATICS))

    def test_metadata_names_the_orchestrator_plan(
        self, fake_retrieval_provider: FakeRetrievalProvider, mathematics_cko_with_assessment_items: CanonicalKnowledgeObject
    ) -> None:
        service = _service(fake_retrieval_provider, mathematics_cko_with_assessment_items)

        response = service.generate(CBTRequest(subject_area=SubjectArea.MATHEMATICS))

        assert response.metadata["intent"] == "cbt"
        assert response.metadata["skill_name"] == "cbt_skill"


class TestSubmit:
    def test_correct_answers_are_marked_correct_with_full_marks(
        self, fake_retrieval_provider: FakeRetrievalProvider, mathematics_cko_with_assessment_items: CanonicalKnowledgeObject
    ) -> None:
        service = _service(fake_retrieval_provider, mathematics_cko_with_assessment_items)
        response = service.generate(CBTRequest(subject_area=SubjectArea.MATHEMATICS, num_questions=50))

        # Build answers directly from the ground truth stored in the fixture's assessment items.
        correct_by_code = {item.code: item.correct_answer for item in mathematics_cko_with_assessment_items.assessment_items}
        answers = [
            CBTAnswer(question_id=q.question_id, submitted_answer=correct_by_code[q.question_id.split(":")[1]])
            for q in response.questions
        ]

        result = service.submit(CBTSubmission(cbt_id=response.cbt_id, answers=answers))

        assert result.total_marks_awarded == result.total_marks_possible
        assert result.score_percentage == 100.0
        assert all(r.is_correct for r in result.results)

    def test_wrong_answer_is_marked_incorrect_with_zero_marks(
        self, fake_retrieval_provider: FakeRetrievalProvider, mathematics_cko_with_assessment_items: CanonicalKnowledgeObject
    ) -> None:
        service = _service(fake_retrieval_provider, mathematics_cko_with_assessment_items)
        response = service.generate(CBTRequest(subject_area=SubjectArea.MATHEMATICS, num_questions=1))
        question = response.questions[0]

        result = service.submit(
            CBTSubmission(
                cbt_id=response.cbt_id,
                answers=[CBTAnswer(question_id=question.question_id, submitted_answer="definitely wrong")],
            )
        )

        assert result.results[0].is_correct is False
        assert result.results[0].marks_awarded == 0
        assert result.total_marks_awarded == 0

    def test_grading_is_case_and_whitespace_insensitive(
        self, fake_retrieval_provider: FakeRetrievalProvider, mathematics_cko_with_assessment_items: CanonicalKnowledgeObject
    ) -> None:
        service = _service(fake_retrieval_provider, mathematics_cko_with_assessment_items)
        response = service.generate(CBTRequest(subject_area=SubjectArea.MATHEMATICS, num_questions=1))
        question = response.questions[0]
        item = next(
            i for i in mathematics_cko_with_assessment_items.assessment_items if i.code == question.question_id.split(":")[1]
        )

        result = service.submit(
            CBTSubmission(
                cbt_id=response.cbt_id,
                answers=[CBTAnswer(question_id=question.question_id, submitted_answer=f"  {item.correct_answer.upper()}  ")],
            )
        )

        assert result.results[0].is_correct is True

    def test_missing_answer_is_marked_incorrect_not_raised(
        self, fake_retrieval_provider: FakeRetrievalProvider, mathematics_cko_with_assessment_items: CanonicalKnowledgeObject
    ) -> None:
        service = _service(fake_retrieval_provider, mathematics_cko_with_assessment_items)
        response = service.generate(CBTRequest(subject_area=SubjectArea.MATHEMATICS, num_questions=2))

        result = service.submit(CBTSubmission(cbt_id=response.cbt_id, answers=[]))

        assert all(r.is_correct is False for r in result.results)
        assert all(r.submitted_answer is None for r in result.results)

    def test_result_includes_the_real_explanation(
        self, fake_retrieval_provider: FakeRetrievalProvider, mathematics_cko_with_assessment_items: CanonicalKnowledgeObject
    ) -> None:
        service = _service(fake_retrieval_provider, mathematics_cko_with_assessment_items)
        response = service.generate(CBTRequest(subject_area=SubjectArea.MATHEMATICS, num_questions=1))

        result = service.submit(CBTSubmission(cbt_id=response.cbt_id, answers=[]))

        assert result.results[0].explanation

    def test_unknown_cbt_id_raises_not_found(self, fake_retrieval_provider: FakeRetrievalProvider) -> None:
        service = CBTService(AIOrchestrator(), fake_retrieval_provider)

        with pytest.raises(CBTNotFoundError):
            service.submit(CBTSubmission(cbt_id="does-not-exist", answers=[]))
