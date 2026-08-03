"""
Chat/tutoring-adjacent v1 routes.

Real endpoints
--------------
POST /chat          — full tutor pipeline (Orchestrator → Retrieval → LLM)
POST /questions     — single-turn Q&A via TutorService (no conversation state)
POST /revision      — revision summary via TutorService
POST /cbt/generate  — curriculum-sourced assessment generation
POST /cbt/submit    — deterministic CBT marking

Stubs (501)
-----------
POST /chat/stream, POST /lesson — contract only, not yet implemented.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.ai.skills.cbt.models.models import CBTAnswer, CBTRequest, CBTSubmission
from app.ai.skills.cbt.services.cbt_service import CBTService
from app.ai.skills.cbt.services.exceptions import (
    CBTGenerationError,
    CBTNotFoundError,
    CBTRetrievalError,
)
from app.ai.skills.tutor.models.models import TutorRequest, TutorResponse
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
    CurriculumSourceData,
    LessonRequest,
    LessonResponseData,
    QuestionRequest,
    QuestionResponseData,
    RevisionRequest,
    RevisionResponseData,
    TutorMetadata,
)
from app.core.rate_limit import ai_limit, limiter

router = APIRouter(tags=["chat"])


# ── Private helpers ────────────────────────────────────────────────────────────

def _build_sources(raw_meta: dict) -> list[CurriculumSourceData]:
    """
    Extract the ``retrieved_chunks`` list from *raw_meta* and convert it
    to typed ``CurriculumSourceData`` objects.

    Uses the richer ``retrieved_chunks`` list (added during the RAG
    hardening phase) which carries per-chunk subject/topic/grade/score.
    Falls back gracefully to an empty list when the key is absent (e.g.
    in tests that don't seed the knowledge store).
    """
    return [
        CurriculumSourceData(
            cko_id=chunk["cko_id"],
            subject=chunk.get("subject", ""),
            topic=chunk.get("topic", ""),
            grade=chunk.get("grade", ""),
            score=chunk.get("score", 0.0),
            text_preview=chunk.get("text_preview", ""),
        )
        for chunk in raw_meta.get("retrieved_chunks", [])
    ]


def _build_metadata(raw_meta: dict) -> TutorMetadata:
    """
    Convert the raw ``TutorResponse.metadata`` dict into a typed
    ``TutorMetadata`` model so the OpenAPI schema is fully specified and
    the frontend receives stable, documented field names.
    """
    return TutorMetadata(
        request_id=raw_meta.get("request_id", ""),
        intent=raw_meta.get("intent", "tutor"),
        skill_name=raw_meta.get("skill_name", "tutor_skill"),
        prompt_template_id=raw_meta.get("prompt_template_id"),
        retrieved_count=raw_meta.get("retrieved_count", 0),
        source_cko_ids=raw_meta.get("source_cko_ids", []),
        llm_provider=raw_meta.get("llm_provider", ""),
        llm_model=raw_meta.get("llm_model", ""),
        llm_finish_reason=raw_meta.get("llm_finish_reason"),
        prompt_tokens_estimated=raw_meta.get("prompt_tokens_estimated", 0),
        prompt_tokens_actual=raw_meta.get("prompt_tokens_actual"),
        completion_tokens_actual=raw_meta.get("completion_tokens_actual"),
        prompt_preview=raw_meta.get("prompt_preview", ""),
        rubric_code=raw_meta.get("rubric_code", ""),
        rubric_score=raw_meta.get("rubric_score", 0.0),
        response_is_structured=raw_meta.get("response_is_structured", False),
        session_id=raw_meta.get("session_id"),
    )


# ── POST /chat ─────────────────────────────────────────────────────────────────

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
            request_id=tutor_response.metadata.get("request_id", ""),
            conversation_id=body.conversation_id,
            sources=_build_sources(tutor_response.metadata),
            metadata=_build_metadata(tutor_response.metadata),
        )
    )


# ── POST /chat/stream ──────────────────────────────────────────────────────────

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


# ── POST /questions ────────────────────────────────────────────────────────────

@router.post(
    "/questions",
    response_model=SuccessResponse[QuestionResponseData],
    summary="Direct question answering",
)
@limiter.limit(ai_limit)
async def questions(
    request: Request,
    body: QuestionRequest,
    tutor_service: Annotated[TutorService, Depends(get_tutor_service)],
) -> SuccessResponse[QuestionResponseData]:
    """
    Single-turn question answering — no conversation state.

    Routes through the full Tutor Skill pipeline (Orchestrator → Retrieval
    → Prompt Engine → LLM), identical to ``POST /chat`` but without the
    conversation/session fields.
    """
    tutor_request = TutorRequest(
        text=body.text,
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
        data=QuestionResponseData(
            answer=tutor_response.answer,
            key_points=tutor_response.key_points,
            examples=tutor_response.examples,
            practice_questions=tutor_response.practice_questions,
            learning_outcomes=tutor_response.learning_outcomes,
            confidence=tutor_response.confidence,
            request_id=tutor_response.metadata.get("request_id", ""),
            conversation_id=None,
            sources=_build_sources(tutor_response.metadata),
            metadata=_build_metadata(tutor_response.metadata),
        )
    )


# ── POST /cbt/generate ─────────────────────────────────────────────────────────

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


# ── POST /cbt/submit ───────────────────────────────────────────────────────────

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


# ── POST /revision ─────────────────────────────────────────────────────────────

@router.post(
    "/revision",
    response_model=SuccessResponse[RevisionResponseData],
    summary="Generate a revision summary",
)
@limiter.limit(ai_limit)
async def revision(
    request: Request,
    body: RevisionRequest,
    tutor_service: Annotated[TutorService, Depends(get_tutor_service)],
) -> SuccessResponse[RevisionResponseData]:
    """
    Generate a curriculum-grounded revision summary for a subject/topic.

    The prompt is built from the body fields so the retrieval layer and
    the LLM receive concrete, answerable text.  If the caller supplies
    ``body.text`` explicitly, it is used verbatim; otherwise a clear
    revision question is synthesised from ``subject_area``, ``topic_code``,
    and ``grade_or_year``.
    """
    if body.text.strip():
        question_text = body.text
    elif body.topic_code:
        question_text = (
            f"Please provide a comprehensive revision summary for the topic "
            f"'{body.topic_code}' in {body.subject_area.value.title()}"
            + (f" for {body.grade_or_year}" if body.grade_or_year else "")
            + "."
        )
    else:
        question_text = (
            f"Please provide a comprehensive revision summary for "
            f"{body.subject_area.value.title()}"
            + (f" for {body.grade_or_year}" if body.grade_or_year else "")
            + "."
        )

    tutor_request = TutorRequest(
        text=question_text,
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
        data=RevisionResponseData(
            answer=tutor_response.answer,
            key_points=tutor_response.key_points,
            examples=tutor_response.examples,
            practice_questions=tutor_response.practice_questions,
            learning_outcomes=tutor_response.learning_outcomes,
            confidence=tutor_response.confidence,
            request_id=tutor_response.metadata.get("request_id", ""),
            conversation_id=None,
            sources=_build_sources(tutor_response.metadata),
            metadata=_build_metadata(tutor_response.metadata),
        )
    )


# ── POST /lesson ───────────────────────────────────────────────────────────────

@router.post(
    "/lesson",
    response_model=SuccessResponse[LessonResponseData],
    responses=NOT_IMPLEMENTED_RESPONSES,
    summary="Generate a lesson plan",
)
async def lesson(request: LessonRequest) -> SuccessResponse[LessonResponseData]:
    """Generate a lesson plan for a subject/topic. Always returns 501."""
    not_implemented("Lesson plan generation")
