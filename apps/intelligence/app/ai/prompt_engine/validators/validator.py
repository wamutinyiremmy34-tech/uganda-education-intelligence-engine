"""
BasePromptValidator — abstract contract for checking a built prompt
against its template's declared structure, before rendering.

Validation here is structural (are the required sections present and
non-blank?), never content-quality judgment (is the wording good? is it
grounded?) — the latter is what ``app.ai.skills.tutor.services.evaluator.
TutorResponseEvaluator`` does for a tutor *response*, a different concern
entirely (checking an LLM's output, not a prompt's input).
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.ai.prompt_engine.models.models import PromptSection, PromptTemplate


class BasePromptValidator(ABC):
    """Abstract contract: validate a built section mapping against *template*."""

    @abstractmethod
    def validate(self, template: PromptTemplate, sections: dict[PromptSection, str]) -> list[str]:
        """Return human-readable validation errors; an empty list means valid."""
        ...


class RequiredSectionsValidator(BasePromptValidator):
    """Checks that every section *template* declares as required is present and non-blank."""

    def validate(self, template: PromptTemplate, sections: dict[PromptSection, str]) -> list[str]:
        errors: list[str] = []
        for section in template.required_sections:
            if not sections.get(section, "").strip():
                errors.append(f"Missing required section '{section.value}' for template '{template.template_id}'.")
        return errors
