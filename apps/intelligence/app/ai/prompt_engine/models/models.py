"""
Core data models for the Prompt Engine.

Four shapes:

    PromptSection    — the controlled vocabulary of composable prompt
                        slots (system instructions, curriculum context,
                        retrieved knowledge, ...), generalizing the
                        System Prompt / Curriculum Context / Retrieved
                        Knowledge / Student Question split the Tutor
                        Skill introduced for one skill into a
                        skill-agnostic vocabulary every future skill can
                        draw from.
    PromptTemplate   — identity, version, and required-section structure
                        for one skill's prompt — no content field, exactly
                        like app.ai.prompts.template.PromptTemplate (see
                        the package README for the relationship between
                        the two).
    PromptContext    — the Prompt Engine's own, skill-agnostic input for
                        building one prompt: learner/conversation state,
                        curriculum scoping, retrieved knowledge, and an
                        open `extra` bag for skill-specific data (e.g.
                        Marking's submitted answer, CBT's question count).
    PromptPreparation — the bundle a PromptEngineService hands back:
                        which template applies and the context assembled
                        for it — everything needed by a future
                        PromptBuilder, without this milestone building
                        one.

Nothing here calls an LLM, builds real prompt text, or authors any
prompt content — see the package README.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

from app.ai.models.models import ConversationContext, StudentContext
from app.ai.routing.enums import Intent
from app.knowledge.repository.models.models import SearchFilter
from app.retrieval.models.models import RetrievedItem


class PromptSection(StrEnum):
    """
    Named, composable slots a prompt template can declare.

    Not exhaustive — extend as new skills need new kinds of section (e.g.
    a future Marking template might add a RUBRIC section). This starting
    set covers every section the Tutor Skill's own (skill-specific)
    prompt builder already uses, plus the additional slots CBT, Revision,
    Lesson Planning, Marking, and Summarization are expected to need.
    """

    SYSTEM_INSTRUCTIONS = "system_instructions"
    CURRICULUM_CONTEXT = "curriculum_context"
    RETRIEVED_KNOWLEDGE = "retrieved_knowledge"
    LEARNER_CONTEXT = "learner_context"
    CONVERSATION_HISTORY = "conversation_history"
    TASK_INSTRUCTIONS = "task_instructions"
    USER_INPUT = "user_input"
    OUTPUT_FORMAT = "output_format"


class PromptTemplate(BaseModel):
    """
    Identity and structure for a prompt template that will be authored in
    a future milestone.

    No content field exists here on purpose — mirrors
    ``app.ai.prompts.template.PromptTemplate``. What this model adds is
    ``required_sections``: which ``PromptSection``s this template's
    (future) content will be composed from, so a ``PromptValidator`` can
    check completeness before any content exists to check for typos in.
    """

    model_config = {"frozen": True, "str_strip_whitespace": True}

    template_id: str = Field(..., min_length=1, description="Unique identifier, e.g. 'tutor.v1'.")
    intent: Intent = Field(..., description="Which Intent this template is registered for.")
    version: str = Field(default="0.1.0", pattern=r"^\d+\.\d+\.\d+$")
    description: str = Field(..., min_length=5, max_length=500)
    required_sections: list[PromptSection] = Field(
        default_factory=list,
        description="Which PromptSections this template's future content must supply.",
    )


class PromptContext(BaseModel):
    """
    The Prompt Engine's own, skill-agnostic input for building one prompt.

    Distinct from ``app.ai.models.OrchestrationContext`` (the AI
    Orchestrator's planning-stage context) — this is a parallel, narrower
    contract scoped to "what does building a prompt need," reusable by
    any of the six skills this engine is designed to support.
    """

    model_config = {"arbitrary_types_allowed": True}

    intent: Intent
    student: StudentContext = Field(default_factory=StudentContext)
    conversation: ConversationContext = Field(default_factory=ConversationContext)
    curriculum_filter: SearchFilter | None = Field(default=None)
    retrieved_ckos: list[RetrievedItem] = Field(default_factory=list)
    conversation_history: list[str] = Field(
        default_factory=list,
        description="Prior turn summaries/text, if the caller has any — no history retrieval happens here.",
    )
    extra: dict[str, Any] = Field(
        default_factory=dict,
        description="Skill-specific data a generic PromptContext can't anticipate (e.g. a submitted answer for Marking).",
    )


class PromptPreparation(BaseModel):
    """The template + context bundle a PromptEngineService assembles for one request."""

    model_config = {"arbitrary_types_allowed": True}

    template: PromptTemplate | None = Field(
        default=None, description="None if no template is registered yet for this intent."
    )
    context: PromptContext
