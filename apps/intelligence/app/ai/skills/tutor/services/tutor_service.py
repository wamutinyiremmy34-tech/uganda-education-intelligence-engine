"""
TutorService — the Tutor Skill's orchestration.

Flow: receive a ``TutorRequest`` -> validate -> determine curriculum
metadata (via ``AIOrchestrator.plan()`` — never bypassed) -> call the
Retrieval Layer when the plan says grounding is needed (via a
``RetrievalProvider`` — never bypassed) -> build a prompt (via an
injected ``BaseTutorPromptBuilder``) -> call the configured LLM provider
(via an injected ``BaseLLM`` — never hardcoded) -> parse the response ->
evaluate it -> return a ``TutorResponse``.

Every collaborator is constructor-injected. Nothing here constructs a
concrete LLM provider, vector store, or embedding model itself — that is
the composition root's job.

``tutor()`` also accepts an optional ``LearningSession`` — when given, its
recent turns (via the existing ``ConversationHistoryService``) are woven
into the prompt as a "Conversation History" section. The built prompt is
validated (non-empty, contains the student's question) and its
approximate token count is recorded on ``TutorResponse.metadata`` before
the LLM is ever called.
"""

from __future__ import annotations

from app.ai.models.models import AIRequest, ConversationContext, OrchestrationPlan, StudentContext
from app.ai.orchestrator.orchestrator import AIOrchestrator
from app.ai.prompt_engine.validators.token_counter import count_tokens
from app.ai.routing.enums import Intent
from app.ai.skills.tutor.models.models import TutorContext, TutorRequest, TutorResponse
from app.ai.skills.tutor.prompts.builder import BaseTutorPromptBuilder, TutorPromptBuilder
from app.ai.skills.tutor.services.evaluator import TutorResponseEvaluator
from app.ai.skills.tutor.services.exceptions import (
    TutorLLMError,
    TutorPromptValidationError,
    TutorRequestValidationError,
    TutorRetrievalError,
)
from app.ai.skills.tutor.services.protocols import RetrievalProvider
from app.ai.skills.tutor.services.response_parser import TutorResponseParser
from app.engine.llm.base import BaseLLM, GenerateRequest, GenerateResponse
from app.learning.history.service import ConversationHistoryService
from app.learning.models.models import LearningSession
from app.retrieval.models.models import RetrievalQuery, RetrievedItem
from app.utils.logging import get_logger

logger = get_logger(__name__)

DEFAULT_TOP_K = 5
DEFAULT_CONVERSATION_HISTORY_LIMIT = 5


class TutorService:
    def __init__(
        self,
        orchestrator: AIOrchestrator,
        retrieval_service: RetrievalProvider,
        llm_provider: BaseLLM,
        prompt_builder: BaseTutorPromptBuilder | None = None,
        response_parser: TutorResponseParser | None = None,
        evaluator: TutorResponseEvaluator | None = None,
        history_service: ConversationHistoryService | None = None,
        top_k: int = DEFAULT_TOP_K,
        conversation_history_limit: int = DEFAULT_CONVERSATION_HISTORY_LIMIT,
    ) -> None:
        self._orchestrator = orchestrator
        self._retrieval_service = retrieval_service
        self._llm = llm_provider
        self._prompt_builder = prompt_builder or TutorPromptBuilder()
        self._response_parser = response_parser or TutorResponseParser()
        self._evaluator = evaluator or TutorResponseEvaluator()
        self._history_service = history_service or ConversationHistoryService()
        self._top_k = top_k
        self._conversation_history_limit = conversation_history_limit

    async def tutor(self, request: TutorRequest, *, session: LearningSession | None = None) -> TutorResponse:
        self._validate(request)

        ai_request = self._to_ai_request(request)
        plan = self._orchestrator.plan(ai_request)

        retrieved_items = self._retrieve(request, plan) if plan.requires_retrieval else []

        context = TutorContext(
            request=request,
            curriculum_filter=plan.context.curriculum_filter,
            retrieved_ckos=retrieved_items,
            prompt_template_id=plan.prompt_template_id,
            conversation_history=self._conversation_history(session),
        )
        prompt_text = self._prompt_builder.build(context)
        self._validate_prompt(prompt_text, request)
        prompt_tokens_estimated = count_tokens(prompt_text)

        llm_response = await self._call_llm(prompt_text)
        parsed = self._response_parser.parse(llm_response.text)
        rubric_score = self._evaluator.evaluate(answer=parsed.answer, retrieved_ckos=retrieved_items)

        response = TutorResponse(
            answer=parsed.answer,
            key_points=parsed.key_points,
            examples=parsed.examples,
            practice_questions=parsed.practice_questions,
            learning_outcomes=parsed.learning_outcomes,
            confidence=rubric_score.overall_score / 100.0,
            metadata={
                "request_id": ai_request.request_id,
                "intent": plan.intent.value,
                "skill_name": plan.skill_name,
                "prompt_template_id": plan.prompt_template_id,
                # Retrieval debug: IDs, scores, and a text preview for each retrieved chunk.
                "source_cko_ids": [item.cko.cko_id for item in retrieved_items],
                "retrieved_chunks": [
                    {
                        "cko_id": item.cko.cko_id,
                        "rank": item.rank,
                        "score": round(item.score, 4),
                        "subject": item.cko.subject.subject_area.value,
                        "topic": item.cko.topic.name,
                        "grade": item.cko.subject.education_level.grade_or_year,
                        "text_preview": item.cko.to_retrieval_text()[:200],
                    }
                    for item in retrieved_items
                ],
                "retrieved_count": len(retrieved_items),
                # LLM debug.
                "llm_provider": llm_response.provider,
                "llm_model": llm_response.model,
                "llm_finish_reason": llm_response.finish_reason,
                "prompt_tokens_actual": llm_response.prompt_tokens,
                "completion_tokens_actual": llm_response.completion_tokens,
                # Prompt debug: first 500 chars is enough to verify structure in tests/logs.
                "prompt_tokens_estimated": prompt_tokens_estimated,
                "prompt_preview": prompt_text[:500],
                # Response quality.
                "rubric_code": rubric_score.rubric_code,
                "rubric_score": rubric_score.overall_score,
                "response_is_structured": parsed.is_structured,
                # Session linkage.
                "session_id": session.session_id if session is not None else None,
            },
        )

        logger.info(
            "tutor_service.completed",
            request_id=ai_request.request_id,
            intent=plan.intent,
            confidence=response.confidence,
            source_cko_count=len(retrieved_items),
            retrieved_scores=[round(item.score, 4) for item in retrieved_items],
            response_is_structured=parsed.is_structured,
            rubric_score=rubric_score.overall_score,
            prompt_tokens_estimated=prompt_tokens_estimated,
        )
        return response

    def _validate(self, request: TutorRequest) -> None:
        if request.topic_code is not None and request.subject_area is None:
            raise TutorRequestValidationError(
                "TutorRequest.topic_code was set without subject_area — a topic code is only "
                "meaningful within a subject."
            )

    def _to_ai_request(self, request: TutorRequest) -> AIRequest:
        return AIRequest(
            text=request.text,
            requested_intent=Intent.TUTOR,
            subject_area=request.subject_area,
            topic_code=request.topic_code,
            curriculum_version_id=request.curriculum_version_id,
            student=StudentContext(
                student_id=request.student_id,
                grade_or_year=request.grade_or_year,
                education_level=request.education_level,
            ),
            conversation=ConversationContext(conversation_id=request.conversation_id),
        )

    def _conversation_history(self, session: LearningSession | None) -> list[str]:
        """Recent turns from *session*, formatted for prompt inclusion — empty when no session was given."""
        if session is None:
            return []
        turns = self._history_service.get_history(session, limit=self._conversation_history_limit)
        return [f"{turn.role.value.title()}: {turn.text}" for turn in turns]

    def _validate_prompt(self, prompt_text: str, request: TutorRequest) -> None:
        if not prompt_text.strip():
            raise TutorPromptValidationError("Built prompt is empty.")
        if request.text not in prompt_text:
            raise TutorPromptValidationError("Built prompt does not include the student's question.")

    def _retrieve(self, request: TutorRequest, plan: OrchestrationPlan) -> list[RetrievedItem]:
        query = RetrievalQuery(text=request.text, top_k=self._top_k, filters=plan.context.curriculum_filter)
        try:
            result = self._retrieval_service.retrieve(query)
        except Exception as exc:  # noqa: BLE001 — wrap every retrieval failure into one typed error
            raise TutorRetrievalError(f"Retrieval failed for this tutor request: {exc}") from exc
        return result.items

    async def _call_llm(self, prompt_text: str) -> GenerateResponse:
        try:
            return await self._llm.generate(GenerateRequest(prompt=prompt_text))
        except Exception as exc:  # noqa: BLE001 — wrap every provider failure into one typed error
            raise TutorLLMError(f"LLM provider failed to generate a tutor response: {exc}") from exc
