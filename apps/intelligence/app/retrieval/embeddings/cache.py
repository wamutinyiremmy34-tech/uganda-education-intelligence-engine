"""
CachedEmbeddingProvider — wraps any ``BaseEmbeddingProvider`` with an
in-memory LRU cache keyed by text, so repeated queries/documents don't
recompute their embedding.

Query and document caches are kept separate (mirroring
``embed_text``/``embed_documents``'s own separation — BGE-family models
encode the same string differently depending on which method embeds it),
so a cache hit is only ever returned for the same method it was
originally computed for.
"""

from __future__ import annotations

from collections import OrderedDict

from app.retrieval.embeddings.base import BaseEmbeddingProvider
from app.retrieval.models.models import EmbeddingResult

DEFAULT_CACHE_SIZE = 1024


class CachedEmbeddingProvider(BaseEmbeddingProvider):
    """Decorates another ``BaseEmbeddingProvider`` with a bounded LRU cache."""

    def __init__(self, provider: BaseEmbeddingProvider, max_size: int = DEFAULT_CACHE_SIZE) -> None:
        self._provider = provider
        self._max_size = max_size
        self._text_cache: OrderedDict[str, EmbeddingResult] = OrderedDict()
        self._document_cache: OrderedDict[str, EmbeddingResult] = OrderedDict()

    @property
    def model_name(self) -> str:
        return self._provider.model_name

    @property
    def dimensions(self) -> int:
        return self._provider.dimensions

    def embed_text(self, text: str) -> EmbeddingResult:
        cached = self._text_cache.get(text)
        if cached is not None:
            self._text_cache.move_to_end(text)
            return cached

        result = self._provider.embed_text(text)
        self._store(self._text_cache, text, result)
        return result

    def embed_documents(self, texts: list[str]) -> list[EmbeddingResult]:
        if not texts:
            return []

        results: list[EmbeddingResult | None] = []
        missing_indices: list[int] = []
        for index, text in enumerate(texts):
            cached = self._document_cache.get(text)
            if cached is not None:
                self._document_cache.move_to_end(text)
                results.append(cached)
            else:
                results.append(None)
                missing_indices.append(index)

        if missing_indices:
            computed = self._provider.embed_documents([texts[i] for i in missing_indices])
            for index, result in zip(missing_indices, computed, strict=True):
                results[index] = result
                self._store(self._document_cache, texts[index], result)

        return [result for result in results if result is not None]

    @property
    def text_cache_size(self) -> int:
        return len(self._text_cache)

    @property
    def document_cache_size(self) -> int:
        return len(self._document_cache)

    def _store(self, cache: OrderedDict[str, EmbeddingResult], key: str, value: EmbeddingResult) -> None:
        cache[key] = value
        cache.move_to_end(key)
        if len(cache) > self._max_size:
            cache.popitem(last=False)
