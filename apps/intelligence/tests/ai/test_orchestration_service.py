"""
Tests for OrchestrationService — the plain-arguments convenience facade
over AIOrchestrator.
"""

from __future__ import annotations

from app.ai.models.models import AIRequest, ConversationContext, StudentContext
from app.ai.orchestrator.orchestrator import AIOrchestrator
from app.ai.routing.enums import Intent
from app.ai.services.orchestration_service import OrchestrationService
from app.knowledge.schemas.enums import SubjectArea


class TestPlan:
    def test_delegates_to_the_injected_orchestrator(self) -> None:
        orchestrator = AIOrchestrator()
        service = OrchestrationService(orchestrator)
        request = AIRequest(text="hi", requested_intent=Intent.TUTOR)

        plan = service.plan(request)

        assert plan.intent == Intent.TUTOR

    def test_uses_a_default_orchestrator_when_none_injected(self) -> None:
        service = OrchestrationService()
        request = AIRequest(text="hi", requested_intent=Intent.CBT)

        plan = service.plan(request)

        assert plan.intent == Intent.CBT


class TestPlanForText:
    def test_builds_a_request_and_plans_it(self) -> None:
        service = OrchestrationService()

        plan = service.plan_for_text(
            "How do I add two fractions?",
            intent=Intent.TUTOR,
            subject_area=SubjectArea.MATHEMATICS,
            topic_code="T-003",
        )

        assert plan.intent == Intent.TUTOR
        assert plan.skill_name == "tutor_skill"
        assert plan.context.curriculum_filter is not None
        assert plan.context.curriculum_filter.subject_area == SubjectArea.MATHEMATICS
        assert plan.context.curriculum_filter.topic_code == "T-003"

    def test_intent_is_optional_and_falls_back_to_default(self) -> None:
        service = OrchestrationService()

        plan = service.plan_for_text("Some question")

        assert plan.intent == Intent.QUESTION_ANSWERING

    def test_student_and_conversation_are_passed_through(self) -> None:
        service = OrchestrationService()
        student = StudentContext(student_id="s-42", grade_or_year="P5")
        conversation = ConversationContext(conversation_id="c-1", turn_index=3)

        plan = service.plan_for_text(
            "hi", intent=Intent.TUTOR, student=student, conversation=conversation
        )

        assert plan.context.student.student_id == "s-42"
        assert plan.context.conversation.conversation_id == "c-1"
        assert plan.context.conversation.turn_index == 3

    def test_default_student_and_conversation_are_empty(self) -> None:
        service = OrchestrationService()

        plan = service.plan_for_text("hi", intent=Intent.TUTOR)

        assert plan.context.student.student_id is None
        assert plan.context.conversation.conversation_id is None
