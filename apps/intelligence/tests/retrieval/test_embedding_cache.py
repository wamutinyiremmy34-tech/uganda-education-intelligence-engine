"""Tests for CachedEmbeddingProvider."""

from __future__ import annotations

from app.retrieval.embeddings.base import BaseEmbeddingProvider
from app.retrieval.embeddings.cache import CachedEmbeddingProvider
from app.retrieval.models.models import EmbeddingResult


class _CountingProvider(BaseEmbeddingProvider):
    """Records every text it was actually asked to embed, to prove cache hits skip it."""

    def __init__(self) -> None:
        self.text_calls: list[str] = []
        self.document_calls: list[list[str]] = []

    @property
    def model_name(self) -> str:
        return "counting-fake"

    @property
    def dimensions(self) -> int:
        return 3

    def embed_text(self, text: str) -> EmbeddingResult:
        self.text_calls.append(text)
        return EmbeddingResult(text=text, vector=[1.0, 0.0, 0.0], model_name=self.model_name, dimensions=3)

    def embed_documents(self, texts: list[str]) -> list[EmbeddingResult]:
        self.document_calls.append(list(texts))
        return [
            EmbeddingResult(text=text, vector=[0.0, 1.0, 0.0], model_name=self.model_name, dimensions=3)
            for text in texts
        ]


class TestCachedEmbeddingProviderIdentity:
    def test_delegates_model_name_and_dimensions(self) -> None:
        inner = _CountingProvider()
        cached = CachedEmbeddingProvider(inner)

        assert cached.model_name == "counting-fake"
        assert cached.dimensions == 3


class TestEmbedTextCaching:
    def test_first_call_delegates_to_the_wrapped_provider(self) -> None:
        inner = _CountingProvider()
        cached = CachedEmbeddingProvider(inner)

        cached.embed_text("what is a fraction?")

        assert inner.text_calls == ["what is a fraction?"]

    def test_repeated_call_with_the_same_text_is_a_cache_hit(self) -> None:
        inner = _CountingProvider()
        cached = CachedEmbeddingProvider(inner)

        cached.embed_text("what is a fraction?")
        cached.embed_text("what is a fraction?")
        cached.embed_text("what is a fraction?")

        assert inner.text_calls == ["what is a fraction?"]

    def test_different_texts_both_delegate(self) -> None:
        inner = _CountingProvider()
        cached = CachedEmbeddingProvider(inner)

        cached.embed_text("a")
        cached.embed_text("b")

        assert inner.text_calls == ["a", "b"]

    def test_cache_hit_returns_the_same_result(self) -> None:
        inner = _CountingProvider()
        cached = CachedEmbeddingProvider(inner)

        first = cached.embed_text("hello")
        second = cached.embed_text("hello")

        assert first == second


class TestEmbedDocumentsCaching:
    def test_first_batch_call_delegates_every_text(self) -> None:
        inner = _CountingProvider()
        cached = CachedEmbeddingProvider(inner)

        cached.embed_documents(["doc a", "doc b"])

        assert inner.document_calls == [["doc a", "doc b"]]

    def test_repeated_batch_is_entirely_cache_hits(self) -> None:
        inner = _CountingProvider()
        cached = CachedEmbeddingProvider(inner)

        cached.embed_documents(["doc a", "doc b"])
        cached.embed_documents(["doc a", "doc b"])

        assert inner.document_calls == [["doc a", "doc b"]]

    def test_partial_overlap_only_computes_the_misses(self) -> None:
        inner = _CountingProvider()
        cached = CachedEmbeddingProvider(inner)

        cached.embed_documents(["doc a", "doc b"])
        cached.embed_documents(["doc b", "doc c"])

        assert inner.document_calls == [["doc a", "doc b"], ["doc c"]]

    def test_results_preserve_input_order_across_cache_hits_and_misses(self) -> None:
        inner = _CountingProvider()
        cached = CachedEmbeddingProvider(inner)

        cached.embed_documents(["doc a"])
        results = cached.embed_documents(["doc a", "doc b"])

        assert [r.text for r in results] == ["doc a", "doc b"]

    def test_empty_batch_is_a_no_op(self) -> None:
        inner = _CountingProvider()
        cached = CachedEmbeddingProvider(inner)

        assert cached.embed_documents([]) == []
        assert inner.document_calls == []

    def test_text_and_document_caches_are_independent(self) -> None:
        inner = _CountingProvider()
        cached = CachedEmbeddingProvider(inner)

        cached.embed_text("shared")
        cached.embed_documents(["shared"])

        assert inner.text_calls == ["shared"]
        assert inner.document_calls == [["shared"]]


class TestCacheEviction:
    def test_evicts_the_least_recently_used_entry_when_full(self) -> None:
        inner = _CountingProvider()
        cached = CachedEmbeddingProvider(inner, max_size=2)

        cached.embed_text("a")
        cached.embed_text("b")
        cached.embed_text("c")  # evicts "a" (least recently used)
        cached.embed_text("a")  # must recompute

        assert inner.text_calls == ["a", "b", "c", "a"]
        assert cached.text_cache_size == 2

    def test_accessing_an_entry_marks_it_as_recently_used(self) -> None:
        inner = _CountingProvider()
        cached = CachedEmbeddingProvider(inner, max_size=2)

        cached.embed_text("a")
        cached.embed_text("b")
        cached.embed_text("a")  # "a" is now most-recently-used
        cached.embed_text("c")  # evicts "b", not "a"
        cached.embed_text("a")  # still cached

        assert inner.text_calls == ["a", "b", "c"]
