"""
Health route — GET /health

Returns a structured health payload that includes:
  - Overall service status
  - Active LLM provider and its readiness
  - Runtime environment
  - Application version

Used by load balancers, container orchestration, and uptime monitors.
"""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.dependencies.llm import get_llm_provider
from app.config.settings import Settings, get_settings
from app.engine.llm.base import BaseLLM
from app.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: str
    llm_provider: str
    llm_model: str
    llm_healthy: bool
    environment: str
    version: str


@router.get("/health", response_model=HealthResponse, summary="Service health check")
async def health(
    settings: Annotated[Settings, Depends(get_settings)],
    llm: Annotated[BaseLLM, Depends(get_llm_provider)],
) -> HealthResponse:
    """
    Return service and dependency health status.

    Performs a lightweight check against the configured LLM provider.
    Does **not** perform a live inference call — only checks readiness.
    """
    llm_status = await llm.health()

    logger.info(
        "health.check",
        llm_provider=llm_status.provider,
        llm_healthy=llm_status.is_healthy,
        environment=settings.ENVIRONMENT,
    )

    return HealthResponse(
        status="healthy",
        llm_provider=llm_status.provider,
        llm_model=llm_status.model,
        llm_healthy=llm_status.is_healthy,
        environment=settings.ENVIRONMENT,
        version=settings.APP_VERSION,
    )
