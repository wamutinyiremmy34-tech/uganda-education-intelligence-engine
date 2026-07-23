"""
Default prompt template registrations — one placeholder per skill this
engine is built to support: Tutor, CBT, Revision, Lesson Planning,
Marking, Summarization (``Intent.CONTENT_SUMMARIZATION``).

Every ``description`` says "content not yet authored" on purpose (mirrors
``app.ai.prompts.template``'s own defaults) — ``required_sections`` is
declared so a future ``PromptValidator`` has something concrete to check
once real content exists, without this milestone authoring any of it.

``Intent.QUESTION_ANSWERING`` and ``Intent.CURRICULUM_SEARCH`` are not
listed here: the task names six specific skills for this engine, a subset
of ``app.ai.routing.enums.Intent``'s eight members. Nothing prevents a
future ``PromptRegistry.register()`` call from adding templates for the
remaining two.
"""

from __future__ import annotations

from app.ai.prompt_engine.models.models import PromptSection, PromptTemplate
from app.ai.routing.enums import Intent

DEFAULT_TEMPLATES: dict[Intent, PromptTemplate] = {
    Intent.TUTOR: PromptTemplate(
        template_id="tutor.v1",
        intent=Intent.TUTOR,
        description="Tutor explanation template (content not yet authored).",
        required_sections=[
            PromptSection.SYSTEM_INSTRUCTIONS,
            PromptSection.CURRICULUM_CONTEXT,
            PromptSection.RETRIEVED_KNOWLEDGE,
            PromptSection.USER_INPUT,
        ],
    ),
    Intent.CBT: PromptTemplate(
        template_id="cbt.v1",
        intent=Intent.CBT,
        description="Computer-based test generation template (content not yet authored).",
        required_sections=[
            PromptSection.SYSTEM_INSTRUCTIONS,
            PromptSection.CURRICULUM_CONTEXT,
            PromptSection.RETRIEVED_KNOWLEDGE,
            PromptSection.TASK_INSTRUCTIONS,
            PromptSection.OUTPUT_FORMAT,
        ],
    ),
    Intent.REVISION: PromptTemplate(
        template_id="revision.v1",
        intent=Intent.REVISION,
        description="Revision summary template (content not yet authored).",
        required_sections=[
            PromptSection.SYSTEM_INSTRUCTIONS,
            PromptSection.CURRICULUM_CONTEXT,
            PromptSection.RETRIEVED_KNOWLEDGE,
            PromptSection.TASK_INSTRUCTIONS,
        ],
    ),
    Intent.LESSON_PLANNING: PromptTemplate(
        template_id="lesson_planning.v1",
        intent=Intent.LESSON_PLANNING,
        description="Lesson plan generation template (content not yet authored).",
        required_sections=[
            PromptSection.SYSTEM_INSTRUCTIONS,
            PromptSection.CURRICULUM_CONTEXT,
            PromptSection.TASK_INSTRUCTIONS,
            PromptSection.OUTPUT_FORMAT,
        ],
    ),
    Intent.MARKING: PromptTemplate(
        template_id="marking.v1",
        intent=Intent.MARKING,
        description="Answer marking template (content not yet authored).",
        required_sections=[
            PromptSection.SYSTEM_INSTRUCTIONS,
            PromptSection.TASK_INSTRUCTIONS,
            PromptSection.USER_INPUT,
            PromptSection.OUTPUT_FORMAT,
        ],
    ),
    Intent.CONTENT_SUMMARIZATION: PromptTemplate(
        template_id="content_summarization.v1",
        intent=Intent.CONTENT_SUMMARIZATION,
        description="Content summarisation template (content not yet authored).",
        required_sections=[
            PromptSection.SYSTEM_INSTRUCTIONS,
            PromptSection.RETRIEVED_KNOWLEDGE,
            PromptSection.TASK_INSTRUCTIONS,
            PromptSection.OUTPUT_FORMAT,
        ],
    ),
}
