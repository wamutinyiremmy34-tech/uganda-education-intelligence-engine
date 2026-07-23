"""
Evaluation v1 routes: POST /evaluation.

Raises 501 — see app/api/v1/_stubs.py and the package README. No
Evaluation Framework metric or scorer runs anywhere here (none exist yet
either — see app.evaluation).
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1._stubs import NOT_IMPLEMENTED_RESPONSES, not_implemented
from app.api.v1.responses import SuccessResponse
from app.api.v1.schemas.evaluation import EvaluationRequest, EvaluationResponseData

router = APIRouter(tags=["evaluation"])



@router.post(
    "/evaluation",
    response_model=SuccessResponse[EvaluationResponseData],
    responses=NOT_IMPLEMENTED_RESPONSES,
    summary="Evaluate a generated response against a rubric",
)
async def evaluate(request: EvaluationRequest) -> SuccessResponse[EvaluationResponseData]:
    """
    Score a generated response. Contract only: intended to call a real
    ``BaseScorer`` implementation (none exists yet). Always returns 501.
    """
    not_implemented("Evaluation")
