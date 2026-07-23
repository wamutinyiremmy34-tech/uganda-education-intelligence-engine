"""
Contract test for BaseReranker — architecture only, no ML reranking exists.
Mirrors the BaseMetric/BaseLLM ABC contract test pattern used elsewhere:
cannot be instantiated directly, and a minimal stub subclass can satisfy it.
"""

from __future__ import annotations

import pytest

from app.knowledge.repository.memory.repository import InMemoryKnowledgeRepository
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.retrieval.models.models import RetrievedItem
from app.retrieval.ranking.base import BaseReranker


class _ReverseOrderReranker(BaseReranker):
    """A trivial stub — reverses the input order. Not a real reranking strategy."""

    def rerank(self, query_text: str, items: list[RetrievedItem]) -> list[RetrievedItem]:
        reversed_items = list(reversed(items))
        return [
            item.model_copy(update={"rank": rank})
            for rank, item in enumerate(reversed_items, start=1)
        ]


class TestBaseReranker:
    def test_cannot_instantiate_directly(self) -> None:
        with pytest.raises(TypeError):
            BaseReranker()  # type: ignore[abstract]

    def test_stub_subclass_satisfies_the_contract(
        self, sample_ckos: list[CanonicalKnowledgeObject]
    ) -> None:
        repository = InMemoryKnowledgeRepository()
        for cko in sample_ckos[:2]:
            repository.save(cko)

        items = [
            RetrievedItem(cko=sample_ckos[0], score=0.5, rank=1),
            RetrievedItem(cko=sample_ckos[1], score=0.9, rank=2),
        ]

        reranker = _ReverseOrderReranker()
        reranked = reranker.rerank("some query", items)

        assert [item.cko.cko_id for item in reranked] == [
            sample_ckos[1].cko_id,
            sample_ckos[0].cko_id,
        ]
        assert [item.rank for item in reranked] == [1, 2]
