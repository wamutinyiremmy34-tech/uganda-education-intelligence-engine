"""
BaseTutorPromptBuilder — abstract contract for composing a tutor prompt
from a ``TutorContext``.

``TutorPromptBuilder`` is the one concrete implementation: it composes the
system prompt, curriculum context, retrieved knowledge, and the student's
question — in that order — using the fixed section templates in
``templates.py``. It is injected into ``TutorService`` (constructor DI,
defaulting to this concrete builder), so a different prompting strategy
can be swapped in entirely without changing ``TutorService``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.ai.skills.tutor.models.models import TutorContext
from app.ai.skills.tutor.prompts.templates import (
    CONVERSATION_HISTORY_HEADER,
    CURRICULUM_CONTEXT_HEADER,
    NO_RETRIEVED_KNOWLEDGE_NOTE,
    RETRIEVED_KNOWLEDGE_HEADER,
    STUDENT_QUESTION_HEADER,
    TUTOR_SYSTEM_PROMPT,
)


class BaseTutorPromptBuilder(ABC):
    """Abstract contract: build one complete prompt string for *context*."""

    @abstractmethod
    def build(self, context: TutorContext) -> str:
        """Compose the full prompt text to send to the LLM provider."""
        ...


class TutorPromptBuilder(BaseTutorPromptBuilder):
    """
    Composes: System Prompt -> Curriculum Context -> Retrieved Knowledge ->
    Student Question, in that order — the four components the Tutor Skill
    task requires prompt template interfaces to support.
    """

    def build(self, context: TutorContext) -> str:
        sections = [
            TUTOR_SYSTEM_PROMPT,
            self._curriculum_context_section(context),
            self._retrieved_knowledge_section(context),
            self._conversation_history_section(context),
            self._student_question_section(context),
        ]
        return "\n\n".join(section for section in sections if section)

    def _curriculum_context_section(self, context: TutorContext) -> str:
        filters = context.curriculum_filter
        if filters is None or filters.is_empty:
            return ""

        lines = [CURRICULUM_CONTEXT_HEADER]
        if filters.subject_area is not None:
            lines.append(f"Subject: {filters.subject_area.value}")
        if filters.education_level is not None:
            lines.append(f"Education level: {filters.education_level.value}")
        if filters.grade_or_year is not None:
            lines.append(f"Grade/Year: {filters.grade_or_year}")
        if filters.topic_code is not None:
            lines.append(f"Topic code: {filters.topic_code}")
        if filters.curriculum_version_id is not None:
            lines.append(f"Curriculum version: {filters.curriculum_version_id}")
        return "\n".join(lines)

    def _retrieved_knowledge_section(self, context: TutorContext) -> str:
        if not context.retrieved_ckos:
            return f"{RETRIEVED_KNOWLEDGE_HEADER}\n{NO_RETRIEVED_KNOWLEDGE_NOTE}"

        parts = [RETRIEVED_KNOWLEDGE_HEADER]
        parts.extend(item.cko.to_retrieval_text() for item in context.retrieved_ckos)
        return "\n\n".join(parts)

    def _conversation_history_section(self, context: TutorContext) -> str:
        if not context.conversation_history:
            return ""
        return "\n".join([CONVERSATION_HISTORY_HEADER, *context.conversation_history])

    def _student_question_section(self, context: TutorContext) -> str:
        return f"{STUDENT_QUESTION_HEADER}\n{context.request.text}"
