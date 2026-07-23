"""Tests for BasePromptBuilder (contract only) and ContextBuilder."""

from __future__ import annotations

import pytest

from app.ai.models.models import StudentContext
from app.ai.prompt_engine.builders.base import BasePromptBuilder
from app.ai.prompt_engine.builders.context_builder import BaseContextBuilder, ContextBuilder
from app.ai.prompt_engine.models.models import PromptContext, PromptSection, PromptTemplate
from app.ai.routing.enums import Intent
from app.knowledge.repository.models.models import SearchFilter
from app.knowledge.schemas.enums import SubjectArea


class _StubPromptBuilder(BasePromptBuilder):
    """Minimal concrete stub proving the ABC contract is usable — no content authored."""

    def build(self, template: PromptTemplate, context: PromptContext) -> dict[PromptSection, str]:
        return {section: "stub" for section in template.required_sections}


class TestBasePromptBuilder:
    def test_cannot_instantiate_directly(self) -> None:
        with pytest.raises(TypeError):
            BasePromptBuilder()  # type: ignore[abstract]

    def test_stub_subclass_satisfies_the_contract(self) -> None:
        template = PromptTemplate(
            template_id="x.v1",
            intent=Intent.TUTOR,
            description="A test template.",
            required_sections=[PromptSection.SYSTEM_INSTRUCTIONS],
        )
        context = PromptContext(intent=Intent.TUTOR)

        sections = _StubPromptBuilder().build(template, context)

        assert sections == {PromptSection.SYSTEM_INSTRUCTIONS: "stub"}


class TestBaseContextBuilder:
    def test_cannot_instantiate_directly(self) -> None:
        with pytest.raises(TypeError):
            BaseContextBuilder()  # type: ignore[abstract]


class TestContextBuilder:
    def test_defaults_every_optional_argument(self) -> None:
        context = ContextBuilder().build(intent=Intent.TUTOR)

        assert context.intent == Intent.TUTOR
        assert context.student == StudentContext()
        assert context.retrieved_ckos == []
        assert context.extra == {}

    def test_carries_through_every_provided_argument(self) -> None:
        student = StudentContext(student_id="s1", grade_or_year="P5")
        curriculum_filter = SearchFilter(subject_area=SubjectArea.MATHEMATICS)

        context = ContextBuilder().build(
            intent=Intent.CBT,
            student=student,
            curriculum_filter=curriculum_filter,
            conversation_history=["previous turn"],
            extra={"question_count": 10},
        )

        assert context.student == student
        assert context.curriculum_filter == curriculum_filter
        assert context.conversation_history == ["previous turn"]
        assert context.extra == {"question_count": 10}

    def test_returns_a_new_list_not_a_reference_to_the_input(self) -> None:
        history = ["turn one"]

        context = ContextBuilder().build(intent=Intent.TUTOR, conversation_history=history)
        history.append("turn two")

        assert context.conversation_history == ["turn one"]
