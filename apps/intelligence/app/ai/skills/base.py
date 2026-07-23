"""
BaseSkill — abstract contract every AI capability (Tutor, CBT, Revision,
Lesson Planning, Question Answering, Content Summarization, Marking,
Curriculum Search) will eventually implement.

No concrete skill exists anywhere in this package — this milestone is
architecture only. When a real skill is built for, say, ``Intent.TUTOR``,
it subclasses ``BaseSkill`` and registers under the same name
``SkillRegistry`` already reserves for that intent (see ``registry.py``).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.ai.models.models import OrchestrationContext
from app.ai.routing.enums import Intent


class BaseSkill(ABC):
    """
    Abstract base class for AI skills.

    Concrete implementations MUST implement:
      - ``name``     — the identifier this skill registers under
      - ``intent``   — which ``Intent`` this skill handles
      - ``execute``  — perform the actual capability (tutoring, CBT
                       generation, marking, ...) for a given context

    ``execute`` is async because a real implementation will need to call an
    LLM (see ``app.engine.llm.base.BaseLLM``) — nothing in this package
    calls it, and no concrete subclass exists here to call.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """The identifier this skill is registered under (see SkillRegistry)."""
        ...

    @property
    @abstractmethod
    def intent(self) -> Intent:
        """Which Intent this skill handles."""
        ...

    @abstractmethod
    async def execute(self, context: OrchestrationContext) -> Any:
        """
        Execute this skill for *context*.

        Not implemented anywhere in this package — this is the seam a
        future milestone (real tutoring logic, CBT generation, marking,
        ...) fills in.
        """
        ...
