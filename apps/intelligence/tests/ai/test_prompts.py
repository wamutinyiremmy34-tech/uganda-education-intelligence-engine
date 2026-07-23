"""
Tests for app.ai.prompts — PromptTemplate's deliberate lack of a content
field, BasePromptSelector's contract, and DeterministicPromptSelector's
registry-lookup behaviour.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.ai.prompts.template import BasePromptSelector, DeterministicPromptSelector, PromptTemplate
from app.ai.routing.enums import Intent


class TestPromptTemplate:
    def test_has_no_content_field(self) -> None:
        template = PromptTemplate(template_id="x.v1", intent=Intent.TUTOR, description="A test template.")
        assert "content" not in PromptTemplate.model_fields
        assert "body" not in PromptTemplate.model_fields
        assert "system_prompt" not in PromptTemplate.model_fields
        assert template.template_id == "x.v1"

    def test_is_frozen(self) -> None:
        template = PromptTemplate(template_id="x.v1", intent=Intent.TUTOR, description="A test template.")
        with pytest.raises(ValidationError):
            template.template_id = "changed"  # type: ignore[misc]

    def test_version_must_be_semver(self) -> None:
        with pytest.raises(ValidationError):
            PromptTemplate(
                template_id="x.v1", intent=Intent.TUTOR, version="not-a-version", description="A test template."
            )


class TestBasePromptSelector:
    def test_cannot_instantiate_directly(self) -> None:
        with pytest.raises(TypeError):
            BasePromptSelector()  # type: ignore[abstract]


class TestDeterministicPromptSelector:
    @pytest.mark.parametrize("intent", list(Intent))
    def test_every_intent_has_a_default_template(self, intent: Intent) -> None:
        selector = DeterministicPromptSelector()

        template = selector.select(intent)

        assert template is not None
        assert template.intent == intent
        assert "not yet authored" in template.description

    def test_unregistered_intent_returns_none(self) -> None:
        selector = DeterministicPromptSelector(templates={})

        assert selector.select(Intent.TUTOR) is None

    def test_custom_registry_is_used_instead_of_defaults(self) -> None:
        custom = PromptTemplate(template_id="custom.v1", intent=Intent.TUTOR, description="A custom template.")
        selector = DeterministicPromptSelector(templates={Intent.TUTOR: custom})

        assert selector.select(Intent.TUTOR) is custom
        assert selector.select(Intent.CBT) is None
