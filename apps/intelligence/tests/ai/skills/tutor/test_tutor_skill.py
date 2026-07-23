"""Tests for TutorSkill — the BaseSkill adapter."""

from __future__ import annotations

from app.ai.models.models import AIRequest, OrchestrationContext
from app.ai.orchestrator.orchestrator import AIOrchestrator
from app.ai.routing.enums import Intent
from app.ai.skills.base import BaseSkill
from app.ai.skills.registry import SkillRegistry
from app.ai.skills.tutor.services.tutor_service import TutorService
from app.ai.skills.tutor.services.tutor_skill import TutorSkill
from tests.ai.skills.tutor.conftest import FakeLLM, FakeRetrievalProvider


def _skill(retrieval: FakeRetrievalProvider, llm: FakeLLM) -> TutorSkill:
    return TutorSkill(TutorService(AIOrchestrator(), retrieval, llm))


class TestTutorSkill:
    def test_is_a_base_skill(self) -> None:
        assert issubclass(TutorSkill, BaseSkill)

    def test_name_matches_the_skill_registry(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        skill = _skill(fake_retrieval_provider, fake_llm)
        assert skill.name == SkillRegistry.skill_name_for(Intent.TUTOR)
        assert skill.name == "tutor_skill"

    def test_intent_is_tutor(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        skill = _skill(fake_retrieval_provider, fake_llm)
        assert skill.intent == Intent.TUTOR

    async def test_execute_reconstructs_a_tutor_request_from_the_context(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        skill = _skill(fake_retrieval_provider, fake_llm)
        request = AIRequest(text="What is a fraction?")
        context = OrchestrationContext(
            request=request, student=request.student, conversation=request.conversation
        )

        response = await skill.execute(context)

        assert len(fake_llm.received_requests) == 1
        assert "What is a fraction?" in fake_llm.received_requests[0].prompt
        assert response.answer
