"""
Search v1 routes: POST /search, POST /search/semantic.

Every handler raises 501 — see app/api/v1/_stubs.py and the package
README. No KnowledgeRepository query or RetrievalService call happens
anywhere here.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1._stubs import NOT_IMPLEMENTED_RESPONSES, not_implemented
from app.api.v1.responses import SuccessResponse
from app.api.v1.schemas.search import SearchRequest, SearchResponseData, SemanticSearchRequest

router = APIRouter(prefix="/search", tags=["search"])



@router.post(
    "",
    response_model=SuccessResponse[SearchResponseData],
    responses=NOT_IMPLEMENTED_RESPONSES,
    summary="Keyword/metadata curriculum search",
)
async def search(request: SearchRequest) -> SuccessResponse[SearchResponseData]:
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
async def search_semantic(request: SemanticSearchRequest) -> SuccessResponse[SearchResponseData]:
    """
    Search CKOs by semantic similarity. Contract only: intended to call
    ``RetrievalService.retrieve()`` — always returns 501.
    """
    not_implemented("Semantic search")
