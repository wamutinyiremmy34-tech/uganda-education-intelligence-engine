"""
AIOrchestrator — deterministically plans what should happen for an
AIRequest, without executing anything.

No LLM is called anywhere in this package. The orchestrator's job ends at
producing an ``OrchestrationPlan``: intent, required skill, whether
retrieval is needed, which prompt template should later be used, and which
curriculum version applies. Executing the skill, running retrieval, and
calling an LLM are all future milestones this plan is designed to feed
into — see the package README.

Naming note: ``app.engine.orchestrator.orchestrator.AIOrchestrator``
already exists and is a different, earlier-milestone class — a simple
capability dispatcher that *does* call an LLM provider directly. This
class is the new, richer, deterministic *planning* layer described by this
milestone; see the package README, "Relationship to the existing
app.engine orchestrator" for the full distinction.
"""

from __future__ import annotations

from app.ai.context.builder import BaseContextBuilder, ContextBuilder
from app.ai.models.models import AIRequest, OrchestrationPlan
from app.ai.prompts.template import BasePromptSelector, DeterministicPromptSelector
from app.ai.routing.enums import Intent
from app.ai.routing.router import BaseIntentRouter, DeterministicIntentRouter
from app.ai.skills.registry import SkillRegistry
from app.retrieval.models.models import RetrievedItem
from app.utils.logging import get_logger

logger = get_logger(__name__)

# Intents that, by default, require grounding in retrieved curriculum
# content before a skill can run well. Overridable per-orchestrator via the
# `retrieval_intents` constructor parameter — this default is a disclosed,
# reasonable starting point, not a hard business rule: LESSON_PLANNING and
# MARKING default to False because those tasks more often operate on
# content a teacher has already specified directly, rather than content
# that needs to be found.
DEFAULT_RETRIEVAL_INTENTS: frozenset[Intent] = frozenset(
    {
        Intent.TUTOR,
        Intent.CBT,
        Intent.REVISION,
        Intent.QUESTION_ANSWERING,
        Intent.CONTENT_SUMMARIZATION,
        Intent.CURRICULUM_SEARCH,
    }
)


class AIOrchestrator:
    """
    Central planning entry point: receive an ``AIRequest``, determine
    intent / required skill / retrieval need / prompt template / curriculum
    version, and return an ``OrchestrationPlan`` — never executing anything.

    Every collaborator is injected (SOLID, dependency inversion): swap the
    router for a model-based one, the prompt selector for a differently
    configured registry, or the retrieval-intent set, without changing this
    class.
    """

    def __init__(
        self,
        router: BaseIntentRouter | None = None,
        context_builder: BaseContextBuilder | None = None,
        prompt_selector: BasePromptSelector | None = None,
        retrieval_intents: frozenset[Intent] = DEFAULT_RETRIEVAL_INTENTS,
    ) -> None:
        self._router = router or DeterministicIntentRouter()
        self._context_builder = context_builder or ContextBuilder()
        self._prompt_selector = prompt_selector or DeterministicPromptSelector()
        self._retrieval_intents = retrieval_intents

    def plan(
        self,
        request: AIRequest,
        *,
        retrieved_ckos: list[RetrievedItem] | None = None,
    ) -> OrchestrationPlan:
        """
        Produce an ``OrchestrationPlan`` for *request*.

        Args:
            request: The inbound request to plan for.
            retrieved_ckos: Already-retrieved CKOs, if a caller ran
                retrieval before calling ``plan()``. Passed straight
                through to the context — this method never calls the
                Retrieval Layer itself.
        """
        intent = self._router.route(request)
        skill_name = SkillRegistry.skill_name_for(intent)
        requires_retrieval = intent in self._retrieval_intents
        template = self._prompt_selector.select(intent)
        context = self._context_builder.build(request, retrieved_ckos=retrieved_ckos)

        plan = OrchestrationPlan(
            request_id=request.request_id,
            intent=intent,
            skill_name=skill_name,
            requires_retrieval=requires_retrieval,
            prompt_template_id=template.template_id if template is not None else None,
            curriculum_version_id=request.curriculum_version_id,
            context=context,
        )

        logger.info(
            "ai_orchestrator.plan",
            request_id=plan.request_id,
            intent=plan.intent,
            skill_name=plan.skill_name,
            requires_retrieval=plan.requires_retrieval,
            prompt_template_id=plan.prompt_template_id,
        )
        return plan
