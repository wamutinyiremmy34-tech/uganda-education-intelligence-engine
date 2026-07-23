"""
BasePromptBuilder — abstract contract for turning a ``PromptTemplate`` +
``PromptContext`` into the actual text for each of the template's
required sections.

No concrete implementation ships in this milestone: deciding what a
section's *text* says is prompt-content authorship, which this task
explicitly defers ("no prompt content yet"). ``app.ai.skills.tutor.
prompts.builder.TutorPromptBuilder`` is the first, skill-specific,
concrete example of a builder that DOES author content — it predates this
generic interface and is not refactored to implement it here (that would
touch an already-shipped, tested, unrelated module). A future milestone
authoring content for another skill could implement this ABC directly, or
migrate ``TutorPromptBuilder`` onto it — see the package README.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.ai.prompt_engine.models.models import PromptContext, PromptSection, PromptTemplate


class BasePromptBuilder(ABC):
    """Abstract contract: build each of *template*'s required sections from *context*."""

    @abstractmethod
    def build(self, template: PromptTemplate, context: PromptContext) -> dict[PromptSection, str]:
        """Return a mapping of section -> text for every section *template* requires."""
        ...
