"""
Root route — GET /

Returns a brief service identity payload useful for quick liveness checks
and service discovery.
"""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.config.settings import Settings, get_settings

router = APIRouter(tags=["root"])


class RootResponse(BaseModel):
    name: str
    version: str
    status: str


@router.get("/", response_model=RootResponse, summary="Service identity")
async def root(
    settings: Annotated[Settings, Depends(get_settings)],
) -> RootResponse:
    """
    Return basic service identity information.

    This endpoint is intentionally lightweight — no database or LLM calls.
    """
    return RootResponse(
        name=settings.APP_NAME,
        version=settings.APP_VERSION,
        status="running",
    )
