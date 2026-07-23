"""Tests for TutorRequest, TutorContext, TutorResponse."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.ai.skills.tutor.models.models import TutorContext, TutorRequest, TutorResponse
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.retrieval.models.models import RetrievedItem


class TestTutorRequest:
    def test_requires_non_blank_text(self) -> None:
        with pytest.raises(ValidationError):
            TutorRequest(text="   ")

    def test_minimal_construction(self) -> None:
        request = TutorRequest(text="What is a fraction?")
        assert request.text == "What is a fraction?"
        assert request.subject_area is None
        assert request.topic_code is None

    def test_strips_whitespace(self) -> None:
        request = TutorRequest(text="  hello  ", student_id="  s1  ")
        assert request.text == "hello"
        assert request.student_id == "s1"


class TestTutorContext:
    def test_defaults_to_no_retrieved_ckos(self) -> None:
        context = TutorContext(request=TutorRequest(text="hi"))
        assert context.retrieved_ckos == []
        assert context.curriculum_filter is None
        assert context.prompt_template_id is None

    def test_carries_retrieved_ckos(self, sample_cko_for_ai_tests: CanonicalKnowledgeObject) -> None:
        item = RetrievedItem(cko=sample_cko_for_ai_tests, score=0.9, rank=1)
        context = TutorContext(request=TutorRequest(text="hi"), retrieved_ckos=[item])
        assert context.retrieved_ckos == [item]


class TestTutorResponse:
    def test_confidence_must_be_within_unit_interval(self) -> None:
        with pytest.raises(ValidationError):
            TutorResponse(answer="ok", confidence=1.5)
        with pytest.raises(ValidationError):
            TutorResponse(answer="ok", confidence=-0.1)

    def test_defaults_for_optional_lists(self) -> None:
        response = TutorResponse(answer="The answer.", confidence=0.5)
        assert response.key_points == []
        assert response.examples == []
        assert response.practice_questions == []
        assert response.learning_outcomes == []
        assert response.metadata == {}

    def test_is_frozen(self) -> None:
        response = TutorResponse(answer="The answer.", confidence=0.5)
        with pytest.raises(ValidationError):
            response.answer = "changed"  # type: ignore[misc]
