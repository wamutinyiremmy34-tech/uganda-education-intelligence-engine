"""
OrchestrationService — convenience facade over AIOrchestrator.

Builds an ``AIRequest`` from plain keyword arguments and produces an
``OrchestrationPlan`` in one call, so callers don't need to construct the
Pydantic request model by hand for the common case. ``AIOrchestrator``
itself remains the fully dependency-injected core — this facade just wraps
it, the same relationship ``RetrievalService`` has to ``Retriever``.
"""

from __future__ import annotations

from app.ai.models.models import AIRequest, ConversationContext, OrchestrationPlan, StudentContext
from app.ai.orchestrator.orchestrator import AIOrchestrator
from app.ai.routing.enums import Intent
from app.knowledge.schemas.enums import SubjectArea
from app.retrieval.models.models import RetrievedItem


class OrchestrationService:
    """High-level entry point: raw request parameters -> OrchestrationPlan."""

    def __init__(self, orchestrator: AIOrchestrator | None = None) -> None:
        self._orchestrator = orchestrator or AIOrchestrator()

    def plan(
        self,
        request: AIRequest,
        *,
        retrieved_ckos: list[RetrievedItem] | None = None,
    ) -> OrchestrationPlan:
        """Plan an already-constructed ``AIRequest``."""
        return self._orchestrator.plan(request, retrieved_ckos=retrieved_ckos)

    def plan_for_text(
        self,
        text: str,
        *,
        intent: Intent | None = None,
        subject_area: SubjectArea | None = None,
        topic_code: str | None = None,
        curriculum_version_id: str | None = None,
        student: StudentContext | None = None,
        conversation: ConversationContext | None = None,
    ) -> OrchestrationPlan:
        """
        Build an ``AIRequest`` from plain parameters and plan it in one call.

        Args:
            text: The student's question or instruction text.
            intent: Explicit intent, if already known by the caller.
            subject_area, topic_code, curriculum_version_id: Curriculum
                scoping fields, passed straight onto the ``AIRequest``.
            student, conversation: Pre-built context objects; default to
                empty ``StudentContext`` / ``ConversationContext`` instances.
        """
        request = AIRequest(
            text=text,
            requested_intent=intent,
            subject_area=subject_area,
            topic_code=topic_code,
            curriculum_version_id=curriculum_version_id,
            student=student or StudentContext(),
            conversation=conversation or ConversationContext(),
        )
        return self.plan(request)
