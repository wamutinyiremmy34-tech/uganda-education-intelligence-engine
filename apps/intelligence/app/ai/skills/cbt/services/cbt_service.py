"""
CBTService — the CBT Skill's orchestration.

Flow: receive a ``CBTRequest`` -> determine curriculum metadata (via
``AIOrchestrator.plan()`` — never bypassed, exactly like ``TutorService``)
-> retrieve curriculum content (via the same ``RetrievalProvider`` Protocol
``TutorService`` uses — never bypassed) -> pool the retrieved CKOs'
already-authored ``AssessmentItem``s, filtered by difficulty/question type
-> randomly sample the requested count -> return a ``CBTResponse``.

``submit()` marks a previously generated test: it never re-derives
correctness from an LLM — every ``AssessmentItem.correct_answer`` is
already known, curriculum-authored ground truth (see
``app/ai/skills/cbt/README.md`` for why this skill deliberately never
calls an LLM), so grading is a deterministic string comparison.

Every collaborator is constructor-injected, exactly matching
``TutorService``'s dependency injection style.
"""

from __future__ import annotations

import random
from uuid import uuid4

from app.ai.models.models import AIRequest, OrchestrationPlan, StudentContext
from app.ai.orchestrator.orchestrator import AIOrchestrator
from app.ai.routing.enums import Intent
from app.ai.skills.cbt.models.models import (
    CBTQuestion,
    CBTQuestionResult,
    CBTRequest,
    CBTResponse,
    CBTResult,
    CBTSubmission,
)
from app.ai.skills.cbt.services.exceptions import (
    CBTGenerationError,
    CBTNotFoundError,
    CBTRetrievalError,
)
from app.ai.skills.cbt.services.repository import (
    BaseCBTRepository,
    GeneratedCBT,
    GeneratedQuestion,
    InMemoryCBTRepository,
)
from app.ai.skills.tutor.services.protocols import RetrievalProvider
from app.knowledge.schemas.content import AssessmentItem
from app.retrieval.models.models import RetrievalQuery, RetrievedItem
from app.utils.logging import get_logger

logger = get_logger(__name__)

DEFAULT_TOP_K = 20


class CBTService:
    def __init__(
        self,
        orchestrator: AIOrchestrator,
        retrieval_service: RetrievalProvider,
        cbt_repository: BaseCBTRepository | None = None,
        top_k: int = DEFAULT_TOP_K,
        rng: random.Random | None = None,
    ) -> None:
        self._orchestrator = orchestrator
        self._retrieval_service = retrieval_service
        self._repository = cbt_repository or InMemoryCBTRepository()
        self._top_k = top_k
        self._rng = rng or random.Random()

    def generate(self, request: CBTRequest) -> CBTResponse:
        ai_request = self._to_ai_request(request)
        plan = self._orchestrator.plan(ai_request)
        retrieved_items = self._retrieve(ai_request, plan) if plan.requires_retrieval else []

        pool = self._collect_eligible_items(retrieved_items, request)
        if not pool:
            scope = request.subject_area.value + (f" topic '{request.topic_code}'" if request.topic_code else "")
            raise CBTGenerationError(
                f"No eligible assessment items found for {scope} matching the requested "
                "difficulty/question types."
            )

        selected = self._select(pool, request.num_questions)
        cbt_id = str(uuid4())
        generated_questions = [
            GeneratedQuestion(question_id=f"{cko_id}:{item.code}", cko_id=cko_id, item=item)
            for cko_id, item in selected
        ]
        self._repository.save(GeneratedCBT(cbt_id=cbt_id, questions=generated_questions))

        public_questions = [
            CBTQuestion(
                question_id=gq.question_id,
                question=gq.item.question,
                item_type=gq.item.item_type,
                difficulty=gq.item.difficulty,
                options=gq.item.options,
                marks=gq.item.marks,
            )
            for gq in generated_questions
        ]

        response = CBTResponse(
            cbt_id=cbt_id,
            subject_area=request.subject_area,
            topic_code=request.topic_code,
            questions=public_questions,
            total_marks=sum(q.marks for q in public_questions),
            metadata={
                "request_id": ai_request.request_id,
                "intent": plan.intent.value,
                "skill_name": plan.skill_name,
                "source_cko_count": len({gq.cko_id for gq in generated_questions}),
                "candidate_pool_size": len(pool),
            },
        )
        logger.info(
            "cbt_service.generated",
            cbt_id=cbt_id,
            question_count=len(public_questions),
            total_marks=response.total_marks,
        )
        return response

    def submit(self, submission: CBTSubmission) -> CBTResult:
        generated = self._repository.get_by_id(submission.cbt_id)
        if generated is None:
            raise CBTNotFoundError(submission.cbt_id)

        answer_map = {answer.question_id: answer.submitted_answer for answer in submission.answers}
        results = [
            self._grade_one(gq, answer_map.get(gq.question_id)) for gq in generated.questions
        ]

        total_awarded = sum(r.marks_awarded for r in results)
        total_possible = sum(r.marks_possible for r in results)
        score_percentage = (total_awarded / total_possible * 100.0) if total_possible else 0.0

        result = CBTResult(
            cbt_id=submission.cbt_id,
            total_marks_awarded=total_awarded,
            total_marks_possible=total_possible,
            score_percentage=score_percentage,
            results=results,
        )
        logger.info(
            "cbt_service.marked",
            cbt_id=submission.cbt_id,
            score_percentage=score_percentage,
            total_marks_awarded=total_awarded,
            total_marks_possible=total_possible,
        )
        return result

    # ── Internal helpers ───────────────────────────────────────────────────

    def _to_ai_request(self, request: CBTRequest) -> AIRequest:
        scope = request.subject_area.value + (f" topic {request.topic_code}" if request.topic_code else "")
        return AIRequest(
            text=f"Generate a computer-based test for {scope}.",
            requested_intent=Intent.CBT,
            subject_area=request.subject_area,
            topic_code=request.topic_code,
            curriculum_version_id=request.curriculum_version_id,
            student=StudentContext(grade_or_year=request.grade_or_year, education_level=request.education_level),
        )

    def _retrieve(self, ai_request: AIRequest, plan: OrchestrationPlan) -> list[RetrievedItem]:
        query = RetrievalQuery(text=ai_request.text, top_k=self._top_k, filters=plan.context.curriculum_filter)
        try:
            result = self._retrieval_service.retrieve(query)
        except Exception as exc:  # noqa: BLE001 — wrap every retrieval failure into one typed error
            raise CBTRetrievalError(f"Retrieval failed for this CBT request: {exc}") from exc
        return result.items

    def _collect_eligible_items(
        self, retrieved_items: list[RetrievedItem], request: CBTRequest
    ) -> list[tuple[str, AssessmentItem]]:
        pool: list[tuple[str, AssessmentItem]] = []
        seen: set[tuple[str, str]] = set()
        for retrieved in retrieved_items:
            cko = retrieved.cko
            for item in cko.assessment_items:
                if request.difficulty is not None and item.difficulty != request.difficulty:
                    continue
                if request.question_types is not None and item.item_type not in request.question_types:
                    continue
                key = (cko.cko_id, item.code)
                if key in seen:
                    continue
                seen.add(key)
                pool.append((cko.cko_id, item))
        return pool

    def _select(
        self, pool: list[tuple[str, AssessmentItem]], num_questions: int
    ) -> list[tuple[str, AssessmentItem]]:
        if len(pool) <= num_questions:
            return pool
        return self._rng.sample(pool, num_questions)

    def _grade_one(self, gq: GeneratedQuestion, submitted: str | None) -> CBTQuestionResult:
        is_correct = submitted is not None and submitted.strip().casefold() == gq.item.correct_answer.strip().casefold()
        return CBTQuestionResult(
            question_id=gq.question_id,
            question=gq.item.question,
            submitted_answer=submitted,
            correct_answer=gq.item.correct_answer,
            is_correct=is_correct,
            marks_awarded=gq.item.marks if is_correct else 0,
            marks_possible=gq.item.marks,
            explanation=gq.item.explanation,
        )
