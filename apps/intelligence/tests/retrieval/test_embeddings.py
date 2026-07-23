"""
Tests for the embedding abstraction and its SentenceTransformer
implementation — vector shape, determinism, and (crucially) semantic
relevance: closely related texts must embed closer together than unrelated
ones. Uses the session-scoped real model — no LLM is involved anywhere.
"""

from __future__ import annotations

import math

import pytest

from app.retrieval.embeddings.base import BaseEmbeddingProvider
from app.retrieval.embeddings.sentence_transformer import (
    DEFAULT_MODEL_NAME,
    SentenceTransformerEmbeddingProvider,
)


def _cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


class TestDefaultModel:
    def test_default_model_name_is_bge_small(self) -> None:
        assert DEFAULT_MODEL_NAME == "BAAI/bge-small-en-v1.5"


class TestProviderShape:
    def test_reports_its_model_name(self, real_embedding_provider: BaseEmbeddingProvider) -> None:
        assert real_embedding_provider.model_name == DEFAULT_MODEL_NAME

    def test_reports_384_dimensions_for_bge_small(
        self, real_embedding_provider: BaseEmbeddingProvider
    ) -> None:
        assert real_embedding_provider.dimensions == 384


class TestEmbedText:
    def test_returns_a_vector_of_the_reported_dimensionality(
        self, real_embedding_provider: BaseEmbeddingProvider
    ) -> None:
        result = real_embedding_provider.embed_text("What is a fraction?")

        assert len(result.vector) == real_embedding_provider.dimensions
        assert result.dimensions == real_embedding_provider.dimensions
        assert result.model_name == real_embedding_provider.model_name

    def test_preserves_the_original_query_text_not_the_instruction_prefix(
        self, real_embedding_provider: BaseEmbeddingProvider
    ) -> None:
        result = real_embedding_provider.embed_text("What is a fraction?")
        assert result.text == "What is a fraction?"

    def test_is_deterministic_for_the_same_input(
        self, real_embedding_provider: BaseEmbeddingProvider
    ) -> None:
        first = real_embedding_provider.embed_text("What is a fraction?")
        second = real_embedding_provider.embed_text("What is a fraction?")
        assert first.vector == second.vector

    def test_vectors_are_normalised(self, real_embedding_provider: BaseEmbeddingProvider) -> None:
        result = real_embedding_provider.embed_text("What is a fraction?")
        norm = math.sqrt(sum(v * v for v in result.vector))
        assert norm == pytest.approx(1.0, abs=1e-4)


class TestEmbedDocuments:
    def test_returns_one_result_per_input_in_order(
        self, real_embedding_provider: BaseEmbeddingProvider
    ) -> None:
        texts = ["A fraction is a part of a whole.", "Photosynthesis uses sunlight."]

        results = real_embedding_provider.embed_documents(texts)

        assert [r.text for r in results] == texts
        assert all(len(r.vector) == real_embedding_provider.dimensions for r in results)

    def test_empty_list_returns_empty_list(
        self, real_embedding_provider: BaseEmbeddingProvider
    ) -> None:
        assert real_embedding_provider.embed_documents([]) == []


class TestSemanticRelevance:
    """The whole point of this provider: related text must embed closer together."""

    def test_fraction_query_is_closer_to_fraction_passage_than_unrelated_passage(
        self, real_embedding_provider: BaseEmbeddingProvider
    ) -> None:
        query = real_embedding_provider.embed_text("How do I add two fractions together?")
        docs = real_embedding_provider.embed_documents(
            [
                "A fraction represents a part of a whole, written as numerator over denominator.",
                "Photosynthesis is the process by which plants convert sunlight into energy.",
            ]
        )

        sim_to_fractions = _cosine(query.vector, docs[0].vector)
        sim_to_photosynthesis = _cosine(query.vector, docs[1].vector)

        assert sim_to_fractions > sim_to_photosynthesis

    def test_two_paraphrases_are_closer_than_two_unrelated_sentences(
        self, real_embedding_provider: BaseEmbeddingProvider
    ) -> None:
        docs = real_embedding_provider.embed_documents(
            [
                "The capital of Uganda is Kampala.",
                "Kampala is Uganda's capital city.",
                "Water boils at 100 degrees Celsius at sea level.",
            ]
        )

        paraphrase_similarity = _cosine(docs[0].vector, docs[1].vector)
        unrelated_similarity = _cosine(docs[0].vector, docs[2].vector)

        assert paraphrase_similarity > unrelated_similarity


class TestSentenceTransformerImportGuard:
    def test_raises_a_clear_import_error_when_the_dependency_is_missing(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import builtins

        real_import = builtins.__import__

        def _fake_import(name: str, *args: object, **kwargs: object) -> object:
            if name == "sentence_transformers":
                raise ImportError("simulated missing dependency")
            return real_import(name, *args, **kwargs)

        monkeypatch.setattr(builtins, "__import__", _fake_import)

        with pytest.raises(ImportError, match="sentence-transformers is required"):
            SentenceTransformerEmbeddingProvider()
