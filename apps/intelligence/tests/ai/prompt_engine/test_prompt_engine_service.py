"""Tests for PromptEngineService — prepare() and the render() pipeline."""

from __future__ import annotations

import pytest

from app.ai.prompt_engine.builders.base import BasePromptBuilder
from app.ai.prompt_engine.models.models import PromptContext, PromptSection, PromptTemplate
from app.ai.prompt_engine.services.prompt_engine_service import (
    PromptEngineService,
    PromptValidationError,
)
from app.ai.routing.enums import Intent


class _FillingBuilder(BasePromptBuilder):
    def build(self, template: PromptTemplate, context: PromptContext) -> dict[PromptSection, str]:
        return {section: f"[{section.value}]" for section in template.required_sections}


class _IncompleteBuilder(BasePromptBuilder):
    def build(self, template: PromptTemplate, context: PromptContext) -> dict[PromptSection, str]:
        return {}


class TestPrepare:
    def test_resolves_the_registered_template_and_a_matching_context(self) -> None:
        service = PromptEngineService()

        preparation = service.prepare(intent=Intent.TUTOR)

        assert preparation.template is not None
        assert preparation.template.intent == Intent.TUTOR
        assert preparation.context.intent == Intent.TUTOR

    def test_template_is_none_for_an_unregistered_intent(self) -> None:
        service = PromptEngineService()

        preparation = service.prepare(intent=Intent.QUESTION_ANSWERING)

        assert preparation.template is None
        assert preparation.context.intent == Intent.QUESTION_ANSWERING


class TestRender:
    def test_renders_a_complete_prompt_when_the_builder_fills_every_section(self) -> None:
        service = PromptEngineService()
        preparation = service.prepare(intent=Intent.TUTOR)

        rendered = service.render(preparation.template, preparation.context, _FillingBuilder())  # type: ignore[arg-type]

        assert "## System Instructions" in rendered
        assert "## User Input" in rendered

    def test_raises_when_the_builder_omits_a_required_section(self) -> None:
        service = PromptEngineService()
        preparation = service.prepare(intent=Intent.TUTOR)

        with pytest.raises(PromptValidationError) as exc_info:
            service.render(preparation.template, preparation.context, _IncompleteBuilder())  # type: ignore[arg-type]

        assert "tutor.v1" in str(exc_info.value)

    def test_custom_registry_and_collaborators_are_used(self) -> None:
        from app.ai.prompt_engine.registry.registry import PromptRegistry

        custom_template = PromptTemplate(
            template_id="custom.v1",
            intent=Intent.MARKING,
            description="Custom template.",
            required_sections=[PromptSection.TASK_INSTRUCTIONS],
        )
        registry = PromptRegistry(templates={Intent.MARKING: custom_template})
        service = PromptEngineService(registry=registry)

        preparation = service.prepare(intent=Intent.MARKING)

        assert preparation.template == custom_template
