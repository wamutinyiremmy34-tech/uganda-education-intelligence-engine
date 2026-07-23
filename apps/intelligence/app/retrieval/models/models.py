"""
Retrieval layer data models: embeddings, vector store documents/matches, and
the retrieval query/result shapes returned to callers.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, model_validator

from app.knowledge.repository.models.models import SearchFilter
from app.knowledge.schemas.cko import CanonicalKnowledgeObject


class EmbeddingResult(BaseModel):
    """A single text's embedding vector, plus provenance."""

    model_config = {"frozen": True}

    text: str = Field(..., description="The original text this vector represents.")
    vector: list[float] = Field(..., min_length=1)
    model_name: str = Field(..., min_length=1)
    dimensions: int = Field(..., gt=0)

    @model_validator(mode="after")
    def _dimensions_match_vector_length(self) -> EmbeddingResult:
        if self.dimensions != len(self.vector):
            raise ValueError(
                f"dimensions ({self.dimensions}) does not match len(vector) ({len(self.vector)})."
            )
        return self


class VectorDocument(BaseModel):
    """One item to add to / update in a vector store collection."""

    model_config = {"frozen": True}

    id: str = Field(..., min_length=1, description="Stable identifier — the CKO id, for CKO-level indexing.")
    text: str = Field(..., min_length=1, description="The text this embedding was computed from.")
    embedding: list[float] = Field(..., min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)


class VectorSearchMatch(BaseModel):
    """One nearest-neighbour match returned by ``BaseVectorStore.search()``."""

    model_config = {"frozen": True}

    id: str
    text: str
    score: float = Field(..., description="Similarity score — higher means more similar. See vectorstore README for the exact scale.")
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievedItem(BaseModel):
    """
    One retrieved Canonical Knowledge Object, as returned by the Retriever:
    the knowledge object itself, its similarity score, and metadata.
    """

    model_config = {"frozen": True}

    cko: CanonicalKnowledgeObject
    score: float = Field(..., description="Similarity score for this match — higher is more similar.")
    rank: int = Field(..., ge=1, description="1-based position within this query's results.")
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievalQuery(BaseModel):
    """A student question plus retrieval parameters."""

    model_config = {"str_strip_whitespace": True}

    text: str = Field(..., min_length=1, description="The student's question or search text.")
    top_k: int = Field(default=5, ge=1, le=100)
    filters: SearchFilter | None = Field(
        default=None,
        description="Optional scoping filter (subject, education level, topic, curriculum version, ...) — reuses the Knowledge Repository's SearchFilter.",
    )


class RetrievalResult(BaseModel):
    """The Retriever's full response to one ``RetrievalQuery``."""

    model_config = {"frozen": True}

    query_text: str
    items: list[RetrievedItem] = Field(default_factory=list)
    candidates_searched: int = Field(
        default=0, ge=0, description="How many vectors were searched before ranking, for transparency."
    )

    @property
    def is_empty(self) -> bool:
        return not self.items
