"""Tests for CBT Skill models."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.ai.skills.cbt.models.models import (
    CBTAnswer,
    CBTQuestion,
    CBTRequest,
    CBTResponse,
    CBTSubmission,
)
from app.knowledge.schemas.enums import AssessmentItemType, DifficultyLevel, SubjectArea


class TestCBTRequest:
    def test_minimal_construction_defaults(self) -> None:
        request = CBTRequest(subject_area=SubjectArea.MATHEMATICS)
        assert request.num_questions == 10
        assert request.difficulty is None
        assert request.question_types is None

    def test_num_questions_bounds(self) -> None:
        with pytest.raises(ValidationError):
            CBTRequest(subject_area=SubjectArea.MATHEMATICS, num_questions=0)
        with pytest.raises(ValidationError):
            CBTRequest(subject_area=SubjectArea.MATHEMATICS, num_questions=51)


class TestCBTQuestion:
    def test_has_no_answer_or_explanation_field(self) -> None:
        question = CBTQuestion(
            question_id="cko-1:Q-001",
            question="What is 1+1?",
            item_type=AssessmentItemType.MULTIPLE_CHOICE,
            difficulty=DifficultyLevel.REMEMBER,
            options=["1", "2", "3"],
            marks=1,
        )
        assert not hasattr(question, "correct_answer")
        assert not hasattr(question, "explanation")

    def test_is_frozen(self) -> None:
        question = CBTQuestion(
            question_id="cko-1:Q-001",
            question="What is 1+1?",
            item_type=AssessmentItemType.MULTIPLE_CHOICE,
            difficulty=DifficultyLevel.REMEMBER,
            options=["1", "2"],
            marks=1,
        )
        with pytest.raises(ValidationError):
            question.marks = 5  # type: ignore[misc]


class TestCBTResponse:
    def test_defaults(self) -> None:
        response = CBTResponse(subject_area=SubjectArea.MATHEMATICS)
        assert response.questions == []
        assert response.total_marks == 0
        assert response.cbt_id


class TestCBTAnswerAndSubmission:
    def test_answer_requires_non_blank_text(self) -> None:
        with pytest.raises(ValidationError):
            CBTAnswer(question_id="q1", submitted_answer="   ")

    def test_submission_defaults_to_no_answers(self) -> None:
        submission = CBTSubmission(cbt_id="abc")
        assert submission.answers == []
