"""
Chat/tutoring-adjacent v1 routes: POST /chat (real), POST /chat/stream,
POST /questions, POST /cbt/generate (real), POST /cbt/submit (real),
POST /revision, POST /lesson (still stubs — see app/api/v1/_stubs.py and
the package README).

POST /chat builds a ``TutorRequest`` from the incoming ``ChatRequest`` and
calls the real ``TutorService`` (DI-wired in ``app.api.dependencies.
tutor``) — which in turn drives the AI Orchestrator, Retrieval, the
Prompt Engine, and the configured LLM provider. See
``app/ai/skills/tutor/README.md`` for that flow in full.

POST /cbt/generate and POST /cbt/submit call the real ``CBTService``
(DI-wired in ``app.api.dependencies.cbt``) — see
``app/ai/skills/cbt/README.md`` for why CBT generation/marking never
calls an LLM.

``POST /chat``, ``POST /cbt/generate``, and ``POST /cbt/submit`` are
rate-limited (``Settings.RATE_LIMIT_AI``) — these are the routes that
actually call the (metered) Gemma Cloud API or run the retrieval/embedding
pipeline, per the pre-implementation deployment audit's "no rate limiting
anywhere" finding. Deliberately left unauthenticated (no ``require_roles``
gate) — these are the core student-facing product surface, not a
privileged operation; see ``app/auth/README.md`` for the roles that *are*
gated.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.ai.skills.cbt.models.models import CBTAnswer, CBTRequest, CBTSubmission
from app.ai.skills.cbt.services.cbt_service import CBTService
from app.ai.skills.cbt.services.exceptions import (
    CBTGenerationError,
    CBTNotFoundError,
    CBTRetrievalError,
)
from app.ai.skills.tutor.models.models import TutorRequest
from app.ai.skills.tutor.services.exceptions import (
    TutorLLMError,
    TutorPromptValidationError,
    TutorRequestValidationError,
    TutorRetrievalError,
)
from app.ai.skills.tutor.services.tutor_service import TutorService
from app.api.dependencies.cbt import get_cbt_service
from app.api.dependencies.tutor import get_tutor_service
from app.api.v1._stubs import NOT_IMPLEMENTED_RESPONSES, not_implemented
from app.api.v1.responses import SuccessResponse
from app.api.v1.schemas.chat import (
    CBTGenerateRequest,
    CBTGenerateResponseData,
    CBTQuestionData,
    CBTQuestionResultData,
    CBTSubmitRequest,
    CBTSubmitResponseData,
    ChatRequest,
    ChatResponseData,
    ChatStreamRequest,
    LessonRequest,
    LessonResponseData,
    QuestionRequest,
    QuestionResponseData,
    RevisionRequest,
    RevisionResponseData,
)
from app.core.rate_limit import ai_limit, limiter

router = APIRouter(tags=["chat"])


@router.post(
    "/chat",
    response_model=SuccessResponse[ChatResponseData],
    summary="Single-turn or multi-turn tutor chat",
)
@limiter.limit(ai_limit)
async def chat(
    request: Request,
    body: ChatRequest,
    tutor_service: Annotated[TutorService, Depends(get_tutor_service)],
) -> SuccessResponse[ChatResponseData]:
    """
    Send a message to the tutor.

    Routes through the real Tutor Skill pipeline: AI Orchestrator ->
    Retrieval -> Prompt Engine -> the configured LLM provider ->
    structured response.
    """
    tutor_request = TutorRequest(
        text=body.text,
        student_id=body.student_id,
        conversation_id=body.conversation_id,
        subject_area=body.subject_area,
        topic_code=body.topic_code,
        grade_or_year=body.grade_or_year,
        education_level=body.education_level,
        curriculum_version_id=body.curriculum_version_id,
    )

    try:
        tutor_response = await tutor_service.tutor(tutor_request)
    except (TutorRequestValidationError, TutorPromptValidationError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except (TutorRetrievalError, TutorLLMError) as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    return SuccessResponse(
        data=ChatResponseData(
            answer=tutor_response.answer,
            key_points=tutor_response.key_points,
            examples=tutor_response.examples,
            practice_questions=tutor_response.practice_questions,
            learning_outcomes=tutor_response.learning_outcomes,
            confidence=tutor_response.confidence,
            metadata=tutor_response.metadata,
        )
    )


@router.post(
    "/chat/stream",
    response_model=SuccessResponse[ChatResponseData],
    responses=NOT_IMPLEMENTED_RESPONSES,
    summary="Streaming tutor chat",
)
async def chat_stream(request: ChatStreamRequest) -> SuccessResponse[ChatResponseData]:
    """
    Same contract as ``POST /chat``, streamed incrementally in a real
    implementation (e.g. ``text/event-stream``). No streaming response
    exists yet — this always returns 501.
    """
    not_implemented("Streaming chat")


@router.post(
    "/questions",
    response_model=SuccessResponse[QuestionResponseData],
    responses=NOT_IMPLEMENTED_RESPONSES,
    summary="Direct question answering",
)
async def questions(request: QuestionRequest) -> SuccessResponse[QuestionResponseData]:
    """Answer a single question without conversation state. Always returns 501."""
    not_implemented("Question answering")


@router.post(
    "/cbt/generate",
    response_model=SuccessResponse[CBTGenerateResponseData],
    summary="Generate a computer-based test",
)
@limiter.limit(ai_limit)
async def cbt_generate(
    request: Request,
    body: CBTGenerateRequest,
    cbt_service: Annotated[CBTService, Depends(get_cbt_service)],
) -> SuccessResponse[CBTGenerateResponseData]:
    """
    Generate a CBT for a subject/topic.

    Routes through the real CBT Skill pipeline: AI Orchestrator ->
    Retrieval -> sampling from already-authored, curriculum-sourced
    assessment items. See ``app/ai/skills/cbt/README.md``.
    """
    cbt_request = CBTRequest(
        subject_area=body.subject_area,
        topic_code=body.topic_code,
        grade_or_year=body.grade_or_year,
        education_level=body.education_level,
        curriculum_version_id=body.curriculum_version_id,
        num_questions=body.num_questions,
        difficulty=body.difficulty,
        question_types=body.question_types,
    )

    try:
        cbt_response = cbt_service.generate(cbt_request)
    except CBTGenerationError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except CBTRetrievalError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    return SuccessResponse(
        data=CBTGenerateResponseData(
            cbt_id=cbt_response.cbt_id,
            subject_area=cbt_response.subject_area,
            topic_code=cbt_response.topic_code,
            questions=[
                CBTQuestionData(
                    question_id=q.question_id,
                    question=q.question,
                    item_type=q.item_type,
                    difficulty=q.difficulty,
                    options=q.options,
                    marks=q.marks,
                )
                for q in cbt_response.questions
            ],
            total_marks=cbt_response.total_marks,
            metadata=cbt_response.metadata,
        )
    )


@router.post(
    "/cbt/submit",
    response_model=SuccessResponse[CBTSubmitResponseData],
    summary="Submit answers to a generated computer-based test and receive automatic marking",
)
@limiter.limit(ai_limit)
async def cbt_submit(
    request: Request,
    body: CBTSubmitRequest,
    cbt_service: Annotated[CBTService, Depends(get_cbt_service)],
) -> SuccessResponse[CBTSubmitResponseData]:
    """
    Mark a previously generated CBT.

    Grading is deterministic (exact string comparison against the
    curriculum-authored ``correct_answer``) — no LLM call. Raises 404 if
    ``cbt_id`` is unknown or has expired (see ``CBTNotFoundError``).
    """
    submission = CBTSubmission(
        cbt_id=body.cbt_id,
        answers=[CBTAnswer(question_id=a.question_id, submitted_answer=a.submitted_answer) for a in body.answers],
    )

    try:
        result = cbt_service.submit(submission)
    except CBTNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return SuccessResponse(
        data=CBTSubmitResponseData(
            cbt_id=result.cbt_id,
            total_marks_awarded=result.total_marks_awarded,
            total_marks_possible=result.total_marks_possible,
            score_percentage=result.score_percentage,
            results=[
                CBTQuestionResultData(
                    question_id=r.question_id,
                    question=r.question,
                    submitted_answer=r.submitted_answer,
                    correct_answer=r.correct_answer,
                    is_correct=r.is_correct,
                    marks_awarded=r.marks_awarded,
                    marks_possible=r.marks_possible,
                    explanation=r.explanation,
                )
                for r in result.results
            ],
        )
    )


@router.post(
    "/revision",
    response_model=SuccessResponse[RevisionResponseData],
    responses=NOT_IMPLEMENTED_RESPONSES,
    summary="Generate a revision summary",
)
async def revision(request: RevisionRequest) -> SuccessResponse[RevisionResponseData]:
    """Summarise a topic for revision. Always returns 501."""
    not_implemented("Revision summary generation")


@router.post(
    "/lesson",
    response_model=SuccessResponse[LessonResponseData],
    responses=NOT_IMPLEMENTED_RESPONSES,
    summary="Generate a lesson plan",
)
async def lesson(request: LessonRequest) -> SuccessResponse[LessonResponseData]:
    """Generate a lesson plan for a subject/topic. Always returns 501."""
    not_implemented("Lesson plan generation")
