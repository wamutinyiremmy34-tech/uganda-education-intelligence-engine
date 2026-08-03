"""
Search v1 routes: POST /search, POST /search/semantic.

POST /search/semantic is now real — backed by ``RetrievalService`` via
FastAPI DI. POST /search remains a 501 stub (keyword/metadata search
requires a different query path not yet implemented).

Rate-limited (``Settings.RATE_LIMIT_AI``) on both routes.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.api.dependencies.tutor import get_retrieval_service
from app.api.v1._stubs import NOT_IMPLEMENTED_RESPONSES, not_implemented
from app.api.v1.responses import SuccessResponse
from app.api.v1.schemas.search import (
    SearchRequest,
    SearchResponseData,
    SearchResultItem,
    SemanticSearchRequest,
)
from app.core.rate_limit import ai_limit, limiter
from app.retrieval.models.models import RetrievalQuery
from app.retrieval.services.retrieval_service import RetrievalService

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
    Search CKOs by keyword and curriculum metadata filters.
    Contract only — keyword/metadata search requires a different query path
    not yet implemented. Always returns 501.
    """
    not_implemented("Search")


@router.post(
    "/semantic",
    response_model=SuccessResponse[SearchResponseData],
    summary="Semantic (embedding-based) curriculum search",
)
@limiter.limit(ai_limit)
async def search_semantic(
    request: Request,
    body: SemanticSearchRequest,
    retrieval_service: Annotated[RetrievalService, Depends(get_retrieval_service)],
) -> SuccessResponse[SearchResponseData]:
    """
    Search CKOs by semantic similarity using the live embedding + ChromaDB
    retrieval pipeline.

    Returns up to ``body.top_k`` curriculum items ranked by cosine
    similarity to the query. An empty result set (no CKOs indexed yet) is
    returned as an empty list, not an error.
    """
    query = RetrievalQuery(
        text=body.query,
        top_k=body.top_k,
        filters=None,  # subject_area filtering added once the filter→metadata mapping is validated
    )
    result = retrieval_service.retrieve(query)

    items = [
        SearchResultItem(
            cko_id=item.cko.cko_id,
            display_title=item.cko.display_title,
            score=item.score,
        )
        for item in result.items
    ]

    return SuccessResponse(data=SearchResponseData(query=body.query, results=items))
