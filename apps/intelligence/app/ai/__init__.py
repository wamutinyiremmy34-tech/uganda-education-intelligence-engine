"""
app.ai — the UEIE AI Orchestration Layer.

Receives a request and deterministically plans what should happen next:
intent, required skill, whether retrieval is needed, which prompt template
should later be used, which curriculum version applies. No LLM is called
anywhere in this package, no tutoring/CBT/marking logic is implemented, and
no prompt content is written — see ``README.md`` for the full architecture.

Usage::

    from app.ai.services import OrchestrationService
    from app.ai.routing import Intent

    service = OrchestrationService()
    plan = service.plan_for_text(
        "How do I add two fractions with the same denominator?",
        intent=Intent.TUTOR,
    )
    plan.intent                  # Intent.TUTOR
    plan.skill_name               # "tutor_skill"
    plan.requires_retrieval        # True
    plan.prompt_template_id         # "tutor.v1"
"""

from app.ai.models.models import (
    AIRequest,
    ConversationContext,
    OrchestrationContext,
    OrchestrationPlan,
    StudentContext,
)
from app.ai.orchestrator.orchestrator import AIOrchestrator
from app.ai.routing.enums import Intent
from app.ai.services.orchestration_service import OrchestrationService

__all__ = [
    "AIOrchestrator",
    "OrchestrationService",
    "Intent",
    "AIRequest",
    "StudentContext",
    "ConversationContext",
    "OrchestrationContext",
    "OrchestrationPlan",
]
