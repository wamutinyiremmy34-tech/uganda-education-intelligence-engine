"""Tests for PromptTemplate, PromptContext, PromptPreparation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.ai.prompt_engine.models.models import (
    PromptContext,
    PromptPreparation,
    PromptSection,
    PromptTemplate,
)
from app.ai.routing.enums import Intent


class TestPromptTemplate:
    def test_defaults_to_no_required_sections(self) -> None:
        template = PromptTemplate(template_id="x.v1", intent=Intent.TUTOR, description="A test template.")
        assert template.required_sections == []

    def test_is_frozen(self) -> None:
        template = PromptTemplate(template_id="x.v1", intent=Intent.TUTOR, description="A test template.")
        with pytest.raises(ValidationError):
            template.template_id = "y.v1"  # type: ignore[misc]

    def test_has_no_content_field(self) -> None:
        template = PromptTemplate(template_id="x.v1", intent=Intent.TUTOR, description="A test template.")
        assert not hasattr(template, "content")


class TestPromptContext:
    def test_defaults_are_empty(self) -> None:
        context = PromptContext(intent=Intent.TUTOR)
        assert context.retrieved_ckos == []
        assert context.conversation_history == []
        assert context.extra == {}
        assert context.curriculum_filter is None

    def test_carries_extra_skill_specific_data(self) -> None:
        context = PromptContext(intent=Intent.MARKING, extra={"submitted_answer": "42"})
        assert context.extra["submitted_answer"] == "42"


class TestPromptPreparation:
    def test_template_may_be_none(self) -> None:
        preparation = PromptPreparation(context=PromptContext(intent=Intent.QUESTION_ANSWERING))
        assert preparation.template is None

    def test_carries_a_resolved_template(self) -> None:
        template = PromptTemplate(template_id="x.v1", intent=Intent.TUTOR, description="A test template.")
        preparation = PromptPreparation(template=template, context=PromptContext(intent=Intent.TUTOR))
        assert preparation.template is template


class TestPromptSection:
    def test_has_the_documented_members(self) -> None:
        assert set(PromptSection) == {
            PromptSection.SYSTEM_INSTRUCTIONS,
            PromptSection.CURRICULUM_CONTEXT,
            PromptSection.RETRIEVED_KNOWLEDGE,
            PromptSection.LEARNER_CONTEXT,
            PromptSection.CONVERSATION_HISTORY,
            PromptSection.TASK_INSTRUCTIONS,
            PromptSection.USER_INPUT,
            PromptSection.OUTPUT_FORMAT,
        }
