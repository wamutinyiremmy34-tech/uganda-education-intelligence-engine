"""
BaseContextBuilder — abstract contract for assembling a ``PromptContext``.

Deliberately parallel to (and independent of)
``app.ai.context.builder.BaseContextBuilder``/``ContextBuilder``, which
builds ``app.ai.models.OrchestrationContext`` for the AI Orchestrator's
own planning purposes. This is the Prompt Engine's own, narrower context —
scoped to "what does building a prompt need" — reusable by any of the six
skills this engine targets, not just whichever one the orchestrator is
currently planning for. See the package README's naming-collision note:
this repository already has precedent for two distinctly-scoped classes
named ``ContextBuilder`` in different packages (``app.engine.orchestrator``
vs. ``app.ai.orchestrator``'s own ``AIOrchestrator``, for the same reason).

No retrieval happens here — ``retrieved_ckos`` is accepted as an already-
computed argument, exactly like the orchestrator's own ``ContextBuilder``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.ai.models.models import ConversationContext, StudentContext
from app.ai.prompt_engine.models.models import PromptContext
from app.ai.routing.enums import Intent
from app.knowledge.repository.models.models import SearchFilter
from app.retrieval.models.models import RetrievedItem


class BaseContextBuilder(ABC):
    """Abstract contract: assemble a ``PromptContext`` for one intent."""

    @abstractmethod
    def build(
        self,
        *,
        intent: Intent,
        student: StudentContext | None = None,
        conversation: ConversationContext | None = None,
        curriculum_filter: SearchFilter | None = None,
        retrieved_ckos: list[RetrievedItem] | None = None,
        conversation_history: list[str] | None = None,
        extra: dict[str, Any] | None = None,
    ) -> PromptContext:
        """Assemble a ``PromptContext`` from already-known inputs — no external calls."""
        ...


class ContextBuilder(BaseContextBuilder):
    """Deterministically assembles a ``PromptContext`` from its constructor arguments."""

    def build(
        self,
        *,
        intent: Intent,
        student: StudentContext | None = None,
        conversation: ConversationContext | None = None,
        curriculum_filter: SearchFilter | None = None,
        retrieved_ckos: list[RetrievedItem] | None = None,
        conversation_history: list[str] | None = None,
        extra: dict[str, Any] | None = None,
    ) -> PromptContext:
        return PromptContext(
            intent=intent,
            student=student or StudentContext(),
            conversation=conversation or ConversationContext(),
            curriculum_filter=curriculum_filter,
            retrieved_ckos=list(retrieved_ckos) if retrieved_ckos else [],
            conversation_history=list(conversation_history) if conversation_history else [],
            extra=dict(extra) if extra else {},
        )
