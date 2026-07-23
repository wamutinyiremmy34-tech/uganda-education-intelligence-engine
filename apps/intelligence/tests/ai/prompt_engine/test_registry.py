"""Tests for PromptRegistry."""

from __future__ import annotations

from app.ai.prompt_engine.models.models import PromptSection, PromptTemplate
from app.ai.prompt_engine.registry.registry import PromptRegistry
from app.ai.routing.enums import Intent


class TestPromptRegistryDefaults:
    def test_has_a_template_for_every_supported_skill(self) -> None:
        registry = PromptRegistry()

        for intent in (
            Intent.TUTOR,
            Intent.CBT,
            Intent.REVISION,
            Intent.LESSON_PLANNING,
            Intent.MARKING,
            Intent.CONTENT_SUMMARIZATION,
        ):
            assert registry.get(intent) is not None

    def test_no_default_for_unsupported_intents(self) -> None:
        registry = PromptRegistry()

        assert registry.get(Intent.QUESTION_ANSWERING) is None
        assert registry.get(Intent.CURRICULUM_SEARCH) is None

    def test_default_descriptions_disclose_no_content_yet(self) -> None:
        registry = PromptRegistry()

        for template in registry.all_templates():
            assert "not yet authored" in template.description

    def test_all_templates_returns_six_defaults(self) -> None:
        registry = PromptRegistry()

        assert len(registry.all_templates()) == 6


class TestPromptRegistryMutation:
    def test_register_adds_a_new_template(self) -> None:
        registry = PromptRegistry(templates={})

        registry.register(
            PromptTemplate(template_id="tutor.v2", intent=Intent.TUTOR, description="A newer tutor template.")
        )

        template = registry.get(Intent.TUTOR)
        assert template is not None
        assert template.template_id == "tutor.v2"

    def test_register_overwrites_an_existing_template_for_the_same_intent(self) -> None:
        registry = PromptRegistry()

        registry.register(
            PromptTemplate(template_id="tutor.v2", intent=Intent.TUTOR, description="A newer tutor template.")
        )

        assert registry.get(Intent.TUTOR).template_id == "tutor.v2"  # type: ignore[union-attr]

    def test_unregister_removes_a_template(self) -> None:
        registry = PromptRegistry()

        removed = registry.unregister(Intent.TUTOR)

        assert removed is True
        assert registry.get(Intent.TUTOR) is None

    def test_unregister_of_unknown_intent_returns_false(self) -> None:
        registry = PromptRegistry(templates={})

        assert registry.unregister(Intent.MARKING) is False

    def test_custom_templates_dict_replaces_defaults_entirely(self) -> None:
        custom = PromptTemplate(template_id="custom.v1", intent=Intent.CBT, description="Custom CBT template.")

        registry = PromptRegistry(templates={Intent.CBT: custom})

        assert registry.get(Intent.CBT) == custom
        assert registry.get(Intent.TUTOR) is None


class TestPromptTemplateRequiredSections:
    def test_tutor_template_requires_the_documented_sections(self) -> None:
        registry = PromptRegistry()
        template = registry.get(Intent.TUTOR)

        assert template is not None
        assert PromptSection.SYSTEM_INSTRUCTIONS in template.required_sections
        assert PromptSection.CURRICULUM_CONTEXT in template.required_sections
        assert PromptSection.RETRIEVED_KNOWLEDGE in template.required_sections
        assert PromptSection.USER_INPUT in template.required_sections
