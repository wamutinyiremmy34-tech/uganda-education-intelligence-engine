"""Tests for CBTSkill — the BaseSkill adapter."""

from __future__ import annotations

import pytest

from app.ai.models.models import AIRequest, OrchestrationContext
from app.ai.orchestrator.orchestrator import AIOrchestrator
from app.ai.routing.enums import Intent
from app.ai.skills.base import BaseSkill
from app.ai.skills.cbt.services.cbt_service import CBTService
from app.ai.skills.cbt.services.cbt_skill import CBTSkill
from app.ai.skills.registry import SkillRegistry
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.schemas.enums import SubjectArea
from app.retrieval.models.models import RetrievedItem
from tests.ai.skills.tutor.conftest import FakeRetrievalProvider


def _skill(retrieval: FakeRetrievalProvider) -> CBTSkill:
    return CBTSkill(CBTService(AIOrchestrator(), retrieval))


class TestCBTSkill:
    def test_is_a_base_skill(self) -> None:
        assert issubclass(CBTSkill, BaseSkill)

    def test_name_matches_the_skill_registry(self, fake_retrieval_provider: FakeRetrievalProvider) -> None:
        skill = _skill(fake_retrieval_provider)
        assert skill.name == SkillRegistry.skill_name_for(Intent.CBT)
        assert skill.name == "cbt_skill"

    def test_intent_is_cbt(self, fake_retrieval_provider: FakeRetrievalProvider) -> None:
        assert _skill(fake_retrieval_provider).intent == Intent.CBT

    async def test_execute_generates_a_cbt_from_the_context(
        self,
        fake_retrieval_provider: FakeRetrievalProvider,
        mathematics_cko_with_assessment_items: CanonicalKnowledgeObject,
    ) -> None:
        fake_retrieval_provider._items = [RetrievedItem(cko=mathematics_cko_with_assessment_items, score=0.9, rank=1)]
        skill = _skill(fake_retrieval_provider)
        request = AIRequest(text="Give me a test", requested_intent=Intent.CBT, subject_area=SubjectArea.MATHEMATICS)
        context = OrchestrationContext(request=request, student=request.student, conversation=request.conversation)

        response = await skill.execute(context)

        assert response.subject_area == SubjectArea.MATHEMATICS
        assert len(response.questions) > 0

    async def test_execute_without_subject_area_raises(self, fake_retrieval_provider: FakeRetrievalProvider) -> None:
        skill = _skill(fake_retrieval_provider)
        request = AIRequest(text="Give me a test", requested_intent=Intent.CBT)
        context = OrchestrationContext(request=request, student=request.student, conversation=request.conversation)

        with pytest.raises(ValueError, match="subject_area"):
            await skill.execute(context)
