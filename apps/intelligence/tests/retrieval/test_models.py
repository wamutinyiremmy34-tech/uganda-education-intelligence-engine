"""
Tests for app.retrieval.models — EmbeddingResult, VectorDocument,
VectorSearchMatch, RetrievedItem, RetrievalQuery, RetrievalResult.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.retrieval.models.models import (
    EmbeddingResult,
    RetrievalQuery,
    RetrievalResult,
    RetrievedItem,
    VectorDocument,
    VectorSearchMatch,
)


class TestEmbeddingResult:
    def test_valid_construction(self) -> None:
        result = EmbeddingResult(text="hi", vector=[0.1, 0.2, 0.3], model_name="test-model", dimensions=3)
        assert result.dimensions == 3

    def test_dimensions_mismatch_rejected(self) -> None:
        with pytest.raises(ValidationError, match="does not match"):
            EmbeddingResult(text="hi", vector=[0.1, 0.2], model_name="test-model", dimensions=3)

    def test_is_frozen(self) -> None:
        result = EmbeddingResult(text="hi", vector=[0.1], model_name="m", dimensions=1)
        with pytest.raises(ValidationError):
            result.text = "changed"  # type: ignore[misc]


class TestVectorDocument:
    def test_requires_non_empty_id_and_text(self) -> None:
        with pytest.raises(ValidationError):
            VectorDocument(id="", text="x", embedding=[0.1])

    def test_metadata_defaults_to_empty_dict(self) -> None:
        doc = VectorDocument(id="a", text="x", embedding=[0.1])
        assert doc.metadata == {}


class TestVectorSearchMatch:
    def test_construction(self) -> None:
        match = VectorSearchMatch(id="a", text="x", score=0.9, metadata={"k": "v"})
        assert match.score == 0.9


class TestRetrievalQuery:
    def test_defaults(self) -> None:
        query = RetrievalQuery(text="What is a fraction?")
        assert query.top_k == 5
        assert query.filters is None

    def test_top_k_bounds(self) -> None:
        with pytest.raises(ValidationError):
            RetrievalQuery(text="x", top_k=0)
        with pytest.raises(ValidationError):
            RetrievalQuery(text="x", top_k=101)

    def test_blank_text_rejected(self) -> None:
        with pytest.raises(ValidationError):
            RetrievalQuery(text="   ")


class TestRetrievalResult:
    def test_is_empty_true_with_no_items(self) -> None:
        result = RetrievalResult(query_text="q")
        assert result.is_empty is True

    def test_is_empty_false_with_items(self, sample_ckos) -> None:  # type: ignore[no-untyped-def]
        item = RetrievedItem(cko=sample_ckos[0], score=0.9, rank=1)
        result = RetrievalResult(query_text="q", items=[item], candidates_searched=1)
        assert result.is_empty is False
        assert result.candidates_searched == 1
