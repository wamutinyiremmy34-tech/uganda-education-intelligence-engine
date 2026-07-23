"""Tests for RequiredSectionsValidator."""

from __future__ import annotations

from app.ai.prompt_engine.models.models import PromptSection, PromptTemplate
from app.ai.prompt_engine.validators.validator import RequiredSectionsValidator
from app.ai.routing.enums import Intent

_TEMPLATE = PromptTemplate(
    template_id="x.v1",
    intent=Intent.TUTOR,
    description="A test template.",
    required_sections=[PromptSection.SYSTEM_INSTRUCTIONS, PromptSection.USER_INPUT],
)


class TestRequiredSectionsValidator:
    def test_no_errors_when_every_required_section_is_present(self) -> None:
        sections = {PromptSection.SYSTEM_INSTRUCTIONS: "a", PromptSection.USER_INPUT: "b"}

        errors = RequiredSectionsValidator().validate(_TEMPLATE, sections)

        assert errors == []

    def test_reports_a_missing_section(self) -> None:
        sections = {PromptSection.SYSTEM_INSTRUCTIONS: "a"}

        errors = RequiredSectionsValidator().validate(_TEMPLATE, sections)

        assert len(errors) == 1
        assert "user_input" in errors[0]

    def test_reports_a_blank_section_as_missing(self) -> None:
        sections = {PromptSection.SYSTEM_INSTRUCTIONS: "a", PromptSection.USER_INPUT: "   "}

        errors = RequiredSectionsValidator().validate(_TEMPLATE, sections)

        assert len(errors) == 1

    def test_extra_unrequired_sections_do_not_cause_errors(self) -> None:
        sections = {
            PromptSection.SYSTEM_INSTRUCTIONS: "a",
            PromptSection.USER_INPUT: "b",
            PromptSection.OUTPUT_FORMAT: "extra, not required",
        }

        errors = RequiredSectionsValidator().validate(_TEMPLATE, sections)

        assert errors == []

    def test_template_with_no_required_sections_always_passes(self) -> None:
        template = PromptTemplate(template_id="y.v1", intent=Intent.MARKING, description="No requirements.")

        assert RequiredSectionsValidator().validate(template, {}) == []
