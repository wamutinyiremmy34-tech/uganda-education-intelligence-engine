"""
Prompt template interfaces — identity and metadata only, no content.

``PromptTemplate`` deliberately has no ``content`` / ``system_prompt`` /
``body`` field. Writing prompt content is explicitly out of scope for this
milestone: this model exists so the orchestrator can name *which* template
should later be used, without that template's actual text needing to exist
yet.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from pydantic import BaseModel, Field

from app.ai.routing.enums import Intent


class PromptTemplate(BaseModel):
    """
    Identity and metadata for a prompt template that will be authored in a
    future milestone.

    No content field exists here on purpose (see module docstring).
    """

    model_config = {"frozen": True, "str_strip_whitespace": True}

    template_id: str = Field(..., min_length=1, description="Unique identifier, e.g. 'tutor.v1'.")
    intent: Intent = Field(..., description="Which Intent this template is registered for.")
    version: str = Field(default="0.1.0", pattern=r"^\d+\.\d+\.\d+$")
    description: str = Field(
        ..., min_length=5, max_length=500, description="What this template will be used for."
    )


class BasePromptSelector(ABC):
    """
    Abstract base class for prompt template selection.

    Concrete implementations MUST implement ``select``, which returns the
    ``PromptTemplate`` registered for a given ``Intent``, or ``None`` if
    none is registered yet.
    """

    @abstractmethod
    def select(self, intent: Intent) -> PromptTemplate | None:
        """Return the registered ``PromptTemplate`` for *intent*, or ``None``."""
        ...


_DEFAULT_TEMPLATES: dict[Intent, PromptTemplate] = {
    Intent.TUTOR: PromptTemplate(
        template_id="tutor.v1", intent=Intent.TUTOR, description="Tutor explanation template (content not yet authored)."
    ),
    Intent.CBT: PromptTemplate(
        template_id="cbt.v1", intent=Intent.CBT, description="Computer-based test generation template (content not yet authored)."
    ),
    Intent.REVISION: PromptTemplate(
        template_id="revision.v1", intent=Intent.REVISION, description="Revision summary template (content not yet authored)."
    ),
    Intent.LESSON_PLANNING: PromptTemplate(
        template_id="lesson_planning.v1",
        intent=Intent.LESSON_PLANNING,
        description="Lesson plan generation template (content not yet authored).",
    ),
    Intent.QUESTION_ANSWERING: PromptTemplate(
        template_id="question_answering.v1",
        intent=Intent.QUESTION_ANSWERING,
        description="Direct question-answering template (content not yet authored).",
    ),
    Intent.CONTENT_SUMMARIZATION: PromptTemplate(
        template_id="content_summarization.v1",
        intent=Intent.CONTENT_SUMMARIZATION,
        description="Content summarisation template (content not yet authored).",
    ),
    Intent.MARKING: PromptTemplate(
        template_id="marking.v1", intent=Intent.MARKING, description="Answer marking template (content not yet authored)."
    ),
    Intent.CURRICULUM_SEARCH: PromptTemplate(
        template_id="curriculum_search.v1",
        intent=Intent.CURRICULUM_SEARCH,
        description="Curriculum search result framing template (content not yet authored).",
    ),
}


class DeterministicPromptSelector(BasePromptSelector):
    """
    Resolves a ``PromptTemplate`` purely by ``Intent`` lookup against a
    fixed registry passed in (or the built-in default, one placeholder
    template per ``Intent``).

    No prompt content is defined anywhere — every default template's
    ``description`` says so explicitly.
    """

    def __init__(self, templates: dict[Intent, PromptTemplate] | None = None) -> None:
        self._templates = dict(templates) if templates is not None else dict(_DEFAULT_TEMPLATES)

    def select(self, intent: Intent) -> PromptTemplate | None:
        return self._templates.get(intent)
