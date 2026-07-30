"""
Search v1 routes: POST /search, POST /search/semantic.

Every handler raises 501 — see app/api/v1/_stubs.py and the package
README. No KnowledgeRepository query or RetrievalService call happens
anywhere here. Rate-limited (``Settings.RATE_LIMIT_AI``) ahead of the real
implementation landing, so the limit is already in place — not an
afterthought bolted on once these routes start doing real, expensive work.
"""

from __future__ import annotations

from fastapi import APIRouter, Request

from app.api.v1._stubs import NOT_IMPLEMENTED_RESPONSES, not_implemented
from app.api.v1.responses import SuccessResponse
from app.api.v1.schemas.search import SearchRequest, SearchResponseData, SemanticSearchRequest
from app.core.rate_limit import ai_limit, limiter

router = APIRouter(prefix="/search", tags=["search"])


@router.post(
    "",
    response_model=SuccessResponse[SearchResponseData],
    responses=NOT_IMPLEMENTED_RESPONSES,
    summary="Keyword/metadata curriculum search",
)
@limiter.limit(ai_limit)
async def search(request: Request, body: SearchRequest) -> SuccessResponse[SearchResponseData]:
    """
    Search CKOs by keyword and curriculum metadata filters. Contract only:
    intended to query a ``KnowledgeRepository``. Always returns 501.
    """
    not_implemented("Search")


@router.post(
    "/semantic",
    response_model=SuccessResponse[SearchResponseData],
    responses=NOT_IMPLEMENTED_RESPONSES,
    summary="Semantic (embedding-based) curriculum search",
)
@limiter.limit(ai_limit)
async def search_semantic(request: Request, body: SemanticSearchRequest) -> SuccessResponse[SearchResponseData]:
    """
    Search CKOs by semantic similarity. Contract only: intended to call
    ``RetrievalService.retrieve()`` — always returns 501.
    """
    not_implemented("Semantic search")
