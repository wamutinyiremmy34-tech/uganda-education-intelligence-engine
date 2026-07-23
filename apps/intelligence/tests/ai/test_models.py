"""
Tests for app.ai.models — AIRequest, StudentContext, ConversationContext,
OrchestrationContext, OrchestrationPlan.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.ai.models.models import (
    AIRequest,
    ConversationContext,
    OrchestrationContext,
    OrchestrationPlan,
    StudentContext,
)
from app.ai.routing.enums import Intent
from app.knowledge.schemas.enums import EducationLevel


class TestStudentContext:
    def test_defaults(self) -> None:
        student = StudentContext()
        assert student.student_id is None
        assert student.preferred_language == "en"

    def test_accepts_education_level(self) -> None:
        student = StudentContext(education_level=EducationLevel.PRIMARY, grade_or_year="P5")
        assert student.education_level == EducationLevel.PRIMARY


class TestConversationContext:
    def test_defaults(self) -> None:
        conversation = ConversationContext()
        assert conversation.turn_index == 0
        assert conversation.history_summary is None

    def test_turn_index_cannot_be_negative(self) -> None:
        with pytest.raises(ValidationError):
            ConversationContext(turn_index=-1)


class TestAIRequest:
    def test_minimal_construction(self) -> None:
        request = AIRequest(text="What is a fraction?")
        assert request.requested_intent is None
        assert isinstance(request.student, StudentContext)
        assert isinstance(request.conversation, ConversationContext)
        assert request.request_id

    def test_blank_text_rejected(self) -> None:
        with pytest.raises(ValidationError):
            AIRequest(text="   ")

    def test_each_request_gets_a_unique_id(self) -> None:
        first = AIRequest(text="a")
        second = AIRequest(text="b")
        assert first.request_id != second.request_id

    def test_requested_intent_round_trips(self) -> None:
        request = AIRequest(text="Generate a test", requested_intent=Intent.CBT)
        assert request.requested_intent == Intent.CBT


class TestOrchestrationContext:
    def test_retrieved_ckos_defaults_to_empty(self) -> None:
        request = AIRequest(text="hi")
        context = OrchestrationContext(
            request=request, student=request.student, conversation=request.conversation
        )
        assert context.retrieved_ckos == []
        assert context.curriculum_filter is None


class TestOrchestrationPlan:
    def test_is_frozen(self) -> None:
        request = AIRequest(text="hi")
        context = OrchestrationContext(
            request=request, student=request.student, conversation=request.conversation
        )
        plan = OrchestrationPlan(
            request_id=request.request_id,
            intent=Intent.TUTOR,
            skill_name="tutor_skill",
            requires_retrieval=True,
            context=context,
        )
        with pytest.raises(ValidationError):
            plan.intent = Intent.CBT  # type: ignore[misc]

    def test_prompt_template_id_defaults_to_none(self) -> None:
        request = AIRequest(text="hi")
        context = OrchestrationContext(
            request=request, student=request.student, conversation=request.conversation
        )
        plan = OrchestrationPlan(
            request_id=request.request_id,
            intent=Intent.TUTOR,
            skill_name="tutor_skill",
            requires_retrieval=True,
            context=context,
        )
        assert plan.prompt_template_id is None
