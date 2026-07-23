"""
Admin v1 routes: GET /admin/health, GET /admin/statistics.

``/admin/health`` is a genuinely working endpoint — reporting service
status is infrastructure, not business logic, and mirrors the existing
root-level ``GET /health`` (deliberately without touching the LLM
provider at all, unlike that endpoint, to stay unambiguously clear of
anything LLM-related per this milestone's constraints).

``/admin/statistics`` is a stub (501) — real counts would require
querying the Knowledge Repository, which is out of scope here.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.v1._stubs import NOT_IMPLEMENTED_RESPONSES, not_implemented
from app.api.v1.responses import SuccessResponse
from app.api.v1.schemas.admin import HealthResponseData, StatisticsResponseData
from app.config.settings import Settings, get_settings

router = APIRouter(prefix="/admin", tags=["admin"])



@router.get(
    "/health",
    response_model=SuccessResponse[HealthResponseData],
    summary="API v1 service health",
)
async def health(
    settings: Annotated[Settings, Depends(get_settings)],
) -> SuccessResponse[HealthResponseData]:
    """
    Report basic service health for the v1 API surface.

    Intentionally lightweight — no LLM provider check, no database call,
    no business logic. Mirrors the root-level ``/health`` endpoint's
    intent at the ``/api/v1`` namespace.
    """
    return SuccessResponse(
        data=HealthResponseData(
            status="healthy",
            version=settings.APP_VERSION,
            environment=settings.ENVIRONMENT,
        )
    )


@router.get(
    "/statistics",
    response_model=SuccessResponse[StatisticsResponseData],
    responses=NOT_IMPLEMENTED_RESPONSES,
    summary="API v1 service statistics",
)
async def statistics() -> SuccessResponse[StatisticsResponseData]:
    """
    Report aggregate service statistics. Contract only: intended to query
    the Knowledge Repository for real counts — always returns 501.
    """
    not_implemented("Statistics")
