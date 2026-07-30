"""
Health route — GET /health

Returns a structured health payload that includes:
  - Overall service status
  - Active LLM provider and its readiness
  - ChromaDB vector store: whether the persist directory is accessible
  - Runtime environment
  - Application version

Used by load balancers, container orchestration, and uptime monitors.
Railway's healthcheckPath in railway.json points here — a non-200
response causes Railway to mark the deployment unhealthy and restart.
"""

from pathlib import Path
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
    llm_mode: str
    chroma_healthy: bool
    chroma_persist_directory: str
    environment: str
    version: str


def _check_chroma(settings: Settings) -> tuple[bool, str]:
    """
    Verify that the ChromaDB persist directory exists and is writable.
    Returns (is_healthy, message). Does not import chromadb — only checks
    the filesystem path so this can't block the health endpoint.
    """
    path = Path(settings.CHROMA_PERSIST_DIRECTORY)
    if not path.exists():
        return False, f"ChromaDB persist directory '{path}' does not exist."
    if not path.is_dir():
        return False, f"ChromaDB persist path '{path}' is not a directory."
    probe = path / ".health_probe"
    try:
        probe.touch()
        probe.unlink()
        return True, "ok"
    except OSError as exc:
        return False, f"ChromaDB persist directory not writable: {exc}"


@router.get("/health", response_model=HealthResponse, summary="Service health check")
async def health(
    settings: Annotated[Settings, Depends(get_settings)],
    llm: Annotated[BaseLLM, Depends(get_llm_provider)],
) -> HealthResponse:
    """
    Return service and dependency health status.

    Performs a lightweight check against the configured LLM provider and
    the ChromaDB persist directory. Does **not** perform a live inference
    call — only checks readiness.
    """
    llm_status = await llm.health()
    chroma_ok, chroma_msg = _check_chroma(settings)

    overall_status = "healthy" if (llm_status.is_healthy and chroma_ok) else "degraded"

    logger.info(
        "health.check",
        status=overall_status,
        llm_provider=llm_status.provider,
        llm_healthy=llm_status.is_healthy,
        chroma_healthy=chroma_ok,
        environment=settings.ENVIRONMENT,
    )

    return HealthResponse(
        status=overall_status,
        llm_provider=llm_status.provider,
        llm_model=llm_status.model,
        llm_healthy=llm_status.is_healthy,
        llm_mode="live" if llm_status.details and not llm_status.details.get("placeholder") else "placeholder",
        chroma_healthy=chroma_ok,
        chroma_persist_directory=settings.CHROMA_PERSIST_DIRECTORY,
        environment=settings.ENVIRONMENT,
        version=settings.APP_VERSION,
    )
