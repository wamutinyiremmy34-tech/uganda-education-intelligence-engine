"""
Request/response schemas for the v1 search endpoints: POST /search,
POST /search/semantic.

Contract only — no route in this package queries the Knowledge Repository
or the Retrieval Layer; these shapes describe the eventual contract.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.knowledge.schemas.enums import SubjectArea


class SearchRequest(BaseModel):
    """A keyword/metadata-scoped curriculum search."""

    model_config = {"str_strip_whitespace": True}

    query: str = Field(..., min_length=1)
    subject_area: SubjectArea | None = Field(default=None)
    topic_code: str | None = Field(default=None)
    top_k: int = Field(default=10, ge=1, le=100)


class SemanticSearchRequest(SearchRequest):
    """
    Same shape as ``SearchRequest`` today. Kept as its own model since a
    real semantic-search implementation (backed by the Retrieval Layer)
    may eventually need embedding-specific parameters without changing the
    plain keyword-search contract.
    """


class SearchResultItem(BaseModel):
    """One search result."""

    cko_id: str
    display_title: str
    score: float = Field(..., description="Relevance/similarity score — higher is more relevant.")


class SearchResponseData(BaseModel):
    """What a completed search will eventually return."""

    query: str
    results: list[SearchResultItem] = Field(default_factory=list)
