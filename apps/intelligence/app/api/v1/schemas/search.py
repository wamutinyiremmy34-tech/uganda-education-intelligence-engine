"""
Request/response schemas for the v1 search endpoints: POST /search,
POST /search/semantic.

Enum fields use ``normalise_str_enum`` so both ``"SCIENCE"`` and
``"science"`` parse correctly — no case-sensitivity requirement on clients.
"""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, BeforeValidator, Field

from app.api.v1.schemas._validators import normalise_str_enum
from app.knowledge.schemas.enums import SubjectArea

_SubjectArea = Annotated[SubjectArea, BeforeValidator(normalise_str_enum)]


class SearchRequest(BaseModel):
    """A keyword/metadata-scoped curriculum search."""

    model_config = {"str_strip_whitespace": True}

    query: str = Field(..., min_length=1)
    subject_area: _SubjectArea | None = Field(default=None)
    topic_code: str | None = Field(default=None)
    top_k: int = Field(default=10, ge=1, le=100)


class SemanticSearchRequest(BaseModel):
    """
    Semantic (embedding-based) curriculum search.

    Same fields as ``SearchRequest``. Kept as its own model so a real
    semantic implementation can add embedding-specific parameters
    (e.g. similarity threshold) without changing the plain keyword-search
    contract.
    """

    model_config = {"str_strip_whitespace": True}

    query: str = Field(..., min_length=1)
    subject_area: _SubjectArea | None = Field(default=None)
    topic_code: str | None = Field(default=None)
    top_k: int = Field(default=10, ge=1, le=100)


class SearchResultItem(BaseModel):
    """One search result."""

    cko_id: str
    display_title: str
    score: float = Field(..., description="Relevance/similarity score — higher is more relevant.")


class SearchResponseData(BaseModel):
    """What a completed search returns."""

    query: str
    results: list[SearchResultItem] = Field(default_factory=list)
