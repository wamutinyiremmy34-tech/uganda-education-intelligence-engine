"""
Admin v1 routes: GET /admin/health, GET /admin/statistics.

``/admin/health`` is a genuinely working endpoint — reporting service
status is infrastructure, not business logic, and mirrors the existing
root-level ``GET /health`` (deliberately without touching the LLM
provider at all, unlike that endpoint, to stay unambiguously clear of
anything LLM-related per this milestone's constraints). Deliberately kept
**unauthenticated**, like the root-level ``/health`` it mirrors — a
platform healthcheck (Railway's `railway.json`, a load balancer, an uptime
monitor) must be able to poll it without a token, and it leaks nothing
sensitive (see ``HealthResponseData``).

``/admin/statistics`` is a stub (501) — real counts would require querying
the Knowledge Repository, which is out of scope here. Gated to
``administrator``/``super_administrator`` — real aggregate operational
statistics is exactly the kind of "AI administration" surface the
pre-implementation deployment audit flagged as unauthenticated, so the
gate is added now even though the endpoint itself is still a stub, rather
than deferring auth to whenever the real implementation lands.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.api.dependencies.auth import require_minimum_role
from app.api.v1._stubs import NOT_IMPLEMENTED_RESPONSES, not_implemented
from app.api.v1.responses import SuccessResponse
from app.api.v1.schemas.admin import HealthResponseData, StatisticsResponseData
from app.auth.models.enums import UserRole
from app.config.settings import Settings, get_settings
from app.core.rate_limit import default_limit, limiter

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get(
    "/health",
    response_model=SuccessResponse[HealthResponseData],
    summary="API v1 service health",
)
@limiter.limit(default_limit)
async def health(
    request: Request,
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
    dependencies=[Depends(require_minimum_role(UserRole.ADMINISTRATOR))],
)
async def statistics() -> SuccessResponse[StatisticsResponseData]:
    """
    Report aggregate service statistics. Contract only: intended to query
    the Knowledge Repository for real counts — always returns 501.
    """
    not_implemented("Statistics")
