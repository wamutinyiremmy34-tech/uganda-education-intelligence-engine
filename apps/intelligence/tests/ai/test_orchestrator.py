"""
Tests for AIOrchestrator — the core planning integration: intent routing,
required skill, retrieval-needed decision, prompt template selection,
curriculum version passthrough, and context assembly, all wired together.
"""

from __future__ import annotations

import pytest

from app.ai.context.builder import ContextBuilder
from app.ai.models.models import AIRequest
from app.ai.orchestrator.orchestrator import DEFAULT_RETRIEVAL_INTENTS, AIOrchestrator
from app.ai.prompts.template import DeterministicPromptSelector, PromptTemplate
from app.ai.routing.enums import Intent
from app.ai.routing.router import BaseIntentRouter
from app.ai.skills.registry import SkillRegistry
from app.knowledge.schemas.enums import SubjectArea
from app.retrieval.models.models import RetrievedItem


class TestPlanBasics:
    def test_plan_carries_the_requests_id(self) -> None:
        orchestrator = AIOrchestrator()
        request = AIRequest(text="hi", requested_intent=Intent.TUTOR)

        plan = orchestrator.plan(request)

        assert plan.request_id == request.request_id

    def test_intent_comes_from_the_router(self) -> None:
        orchestrator = AIOrchestrator()
        request = AIRequest(text="hi", requested_intent=Intent.CBT)

        plan = orchestrator.plan(request)

        assert plan.intent == Intent.CBT

    def test_skill_name_comes_from_the_registry(self) -> None:
        orchestrator = AIOrchestrator()
        request = AIRequest(text="hi", requested_intent=Intent.MARKING)

        plan = orchestrator.plan(request)

        assert plan.skill_name == SkillRegistry.skill_name_for(Intent.MARKING)

    def test_prompt_template_id_comes_from_the_selector(self) -> None:
        orchestrator = AIOrchestrator()
        request = AIRequest(text="hi", requested_intent=Intent.REVISION)

        plan = orchestrator.plan(request)

        assert plan.prompt_template_id == "revision.v1"

    def test_curriculum_version_id_is_passed_through_from_the_request(self) -> None:
        orchestrator = AIOrchestrator()
        request = AIRequest(
            text="hi", requested_intent=Intent.TUTOR, curriculum_version_id="UG-PRI-2018-r2"
        )

        plan = orchestrator.plan(request)

        assert plan.curriculum_version_id == "UG-PRI-2018-r2"

    def test_curriculum_version_id_is_none_when_unset_no_invention(self) -> None:
        orchestrator = AIOrchestrator()
        request = AIRequest(text="hi", requested_intent=Intent.TUTOR)

        plan = orchestrator.plan(request)

        assert plan.curriculum_version_id is None

    def test_context_is_built_from_the_same_request(self) -> None:
        orchestrator = AIOrchestrator()
        request = AIRequest(text="hi", requested_intent=Intent.TUTOR, subject_area=SubjectArea.SCIENCE)

        plan = orchestrator.plan(request)

        assert plan.context.request is request
        assert plan.context.curriculum_filter is not None
        assert plan.context.curriculum_filter.subject_area == SubjectArea.SCIENCE


class TestRequiresRetrieval:
    @pytest.mark.parametrize("intent", sorted(DEFAULT_RETRIEVAL_INTENTS, key=str))
    def test_default_retrieval_intents_require_retrieval(self, intent: Intent) -> None:
        orchestrator = AIOrchestrator()
        request = AIRequest(text="hi", requested_intent=intent)

        plan = orchestrator.plan(request)

        assert plan.requires_retrieval is True

    @pytest.mark.parametrize(
        "intent", sorted(set(Intent) - DEFAULT_RETRIEVAL_INTENTS, key=str)
    )
    def test_non_default_retrieval_intents_do_not_require_retrieval(self, intent: Intent) -> None:
        orchestrator = AIOrchestrator()
        request = AIRequest(text="hi", requested_intent=intent)

        plan = orchestrator.plan(request)

        assert plan.requires_retrieval is False

    def test_retrieval_intents_are_overridable_via_dependency_injection(self) -> None:
        orchestrator = AIOrchestrator(retrieval_intents=frozenset({Intent.MARKING}))
        request = AIRequest(text="hi", requested_intent=Intent.MARKING)

        plan = orchestrator.plan(request)

        assert plan.requires_retrieval is True

        request2 = AIRequest(text="hi", requested_intent=Intent.TUTOR)
        plan2 = orchestrator.plan(request2)
        assert plan2.requires_retrieval is False


class TestDependencyInjection:
    def test_custom_router_is_used(self) -> None:
        class _AlwaysCbtRouter(BaseIntentRouter):
            def route(self, request: AIRequest) -> Intent:
                return Intent.CBT

        orchestrator = AIOrchestrator(router=_AlwaysCbtRouter())
        request = AIRequest(text="anything")

        plan = orchestrator.plan(request)

        assert plan.intent == Intent.CBT

    def test_custom_prompt_selector_is_used(self) -> None:
        custom_template = PromptTemplate(
            template_id="custom.v9", intent=Intent.TUTOR, description="A custom test template."
        )
        selector = DeterministicPromptSelector(templates={Intent.TUTOR: custom_template})
        orchestrator = AIOrchestrator(prompt_selector=selector)
        request = AIRequest(text="hi", requested_intent=Intent.TUTOR)

        plan = orchestrator.plan(request)

        assert plan.prompt_template_id == "custom.v9"

    def test_missing_template_yields_none_not_an_error(self) -> None:
        orchestrator = AIOrchestrator(prompt_selector=DeterministicPromptSelector(templates={}))
        request = AIRequest(text="hi", requested_intent=Intent.TUTOR)

        plan = orchestrator.plan(request)

        assert plan.prompt_template_id is None

    def test_custom_context_builder_is_used(self) -> None:
        sentinel_calls: list[AIRequest] = []

        class _RecordingContextBuilder(ContextBuilder):
            def build(self, request: AIRequest, *, retrieved_ckos=None):  # type: ignore[no-untyped-def, override]
                sentinel_calls.append(request)
                return super().build(request, retrieved_ckos=retrieved_ckos)

        orchestrator = AIOrchestrator(context_builder=_RecordingContextBuilder())
        request = AIRequest(text="hi")

        orchestrator.plan(request)

        assert sentinel_calls == [request]

    def test_default_router_falls_back_to_question_answering(self) -> None:
        # Confirms the default collaborator is a DeterministicIntentRouter
        # (rather than merely testing a private attribute) via its
        # observable behaviour: no requested_intent -> QUESTION_ANSWERING.
        orchestrator = AIOrchestrator()
        request = AIRequest(text="hi")

        plan = orchestrator.plan(request)

        assert plan.intent == Intent.QUESTION_ANSWERING


class TestRetrievedCkosPassthrough:
    def test_retrieved_ckos_reach_the_context_unchanged(
        self, sample_cko_for_ai_tests: object
    ) -> None:
        orchestrator = AIOrchestrator()
        request = AIRequest(text="hi", requested_intent=Intent.TUTOR)
        item = RetrievedItem(cko=sample_cko_for_ai_tests, score=0.75, rank=1)  # type: ignore[arg-type]

        plan = orchestrator.plan(request, retrieved_ckos=[item])

        assert len(plan.context.retrieved_ckos) == 1
        assert plan.context.retrieved_ckos[0].score == 0.75

    def test_defaults_to_empty_when_not_supplied(self) -> None:
        orchestrator = AIOrchestrator()
        request = AIRequest(text="hi", requested_intent=Intent.TUTOR)

        plan = orchestrator.plan(request)

        assert plan.context.retrieved_ckos == []
