"""
Tests for app.ai.skills — BaseSkill's ABC contract (no implementation
exists) and SkillRegistry's deterministic Intent -> skill-name mapping.
"""

from __future__ import annotations

import pytest

from app.ai.models.models import AIRequest, OrchestrationContext
from app.ai.routing.enums import Intent
from app.ai.skills.base import BaseSkill
from app.ai.skills.registry import SkillRegistry


class _StubSkill(BaseSkill):
    """Minimal concrete stub used only to prove the ABC contract is usable."""

    @property
    def name(self) -> str:
        return "stub_skill"

    @property
    def intent(self) -> Intent:
        return Intent.TUTOR

    async def execute(self, context: OrchestrationContext) -> str:
        return "not a real skill — architecture only"


class TestBaseSkill:
    def test_cannot_instantiate_directly(self) -> None:
        with pytest.raises(TypeError):
            BaseSkill()  # type: ignore[abstract]

    async def test_stub_subclass_satisfies_the_contract(self) -> None:
        skill = _StubSkill()
        assert skill.name == "stub_skill"
        assert skill.intent == Intent.TUTOR

        request = AIRequest(text="hi")
        context = OrchestrationContext(
            request=request, student=request.student, conversation=request.conversation
        )
        result = await skill.execute(context)
        assert result == "not a real skill — architecture only"


class TestSkillRegistry:
    def test_all_intents_returns_every_intent_member(self) -> None:
        assert set(SkillRegistry.all_intents()) == set(Intent)

    @pytest.mark.parametrize(
        ("intent", "expected_name"),
        [
            (Intent.TUTOR, "tutor_skill"),
            (Intent.CBT, "cbt_skill"),
            (Intent.REVISION, "revision_skill"),
            (Intent.LESSON_PLANNING, "lesson_planning_skill"),
            (Intent.QUESTION_ANSWERING, "question_answering_skill"),
            (Intent.CONTENT_SUMMARIZATION, "content_summarization_skill"),
            (Intent.MARKING, "marking_skill"),
            (Intent.CURRICULUM_SEARCH, "curriculum_search_skill"),
        ],
    )
    def test_skill_name_for_every_intent(self, intent: Intent, expected_name: str) -> None:
        assert SkillRegistry.skill_name_for(intent) == expected_name

    def test_every_intent_has_a_unique_skill_name(self) -> None:
        names = [SkillRegistry.skill_name_for(intent) for intent in Intent]
        assert len(names) == len(set(names))
