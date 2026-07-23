"""
BasePromptRenderer — abstract contract for turning a completed
``{PromptSection: str}`` mapping into the single string a ``BaseLLM``
provider ultimately receives.

Unlike ``BasePromptBuilder`` (deciding what a section *says* — content
authorship, deferred), rendering is purely structural: given
already-decided section text, in what order and under what formatting do
the sections get joined into one string? That has no "wording" of its
own beyond plain, generic markdown-style headers — the same kind of
boilerplate ``app.ai.skills.tutor.prompts.builder.TutorPromptBuilder``
already uses for its own section headers (e.g. "## Student Question").
So, unlike ``BasePromptBuilder``, this milestone DOES ship one concrete
renderer.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.ai.prompt_engine.models.models import PromptSection


class BasePromptRenderer(ABC):
    """Abstract contract: join a completed section mapping into one prompt string."""

    @abstractmethod
    def render(self, sections: dict[PromptSection, str]) -> str:
        """Return the final prompt text for the given, already-authored sections."""
        ...


class SectionPromptRenderer(BasePromptRenderer):
    """
    Joins sections in ``PromptSection``'s declared order, each under a
    plain markdown heading — skips any section that is absent or blank.

    No instructional wording is authored here; only the heading text is a
    formatted version of the section's own enum name.
    """

    def render(self, sections: dict[PromptSection, str]) -> str:
        parts = [
            f"## {section.value.replace('_', ' ').title()}\n{text}"
            for section in PromptSection
            if (text := sections.get(section, "")).strip()
        ]
        return "\n\n".join(parts)
