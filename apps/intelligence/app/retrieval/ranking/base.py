"""
BaseReranker — abstract contract for reranking initial retrieval results.

No concrete reranker exists yet — this milestone is architecture only. No
ML reranking model (cross-encoder, LLM-as-judge, or otherwise) is
implemented or called anywhere in this package. A future implementation
plugs in here without the Retriever or RetrievalService needing to change:
``rerank()`` takes the Retriever's initial vector-similarity-ranked results
and returns a same-shaped, possibly reordered/rescored list.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.retrieval.models.models import RetrievedItem


class BaseReranker(ABC):
    """
    Abstract base class for rerankers.

    Concrete implementations MUST implement ``rerank``, which takes the
    Retriever's initial similarity-ranked results for one query and returns
    a list of the same items, reordered and/or rescored.
    """

    @abstractmethod
    def rerank(self, query_text: str, items: list[RetrievedItem]) -> list[RetrievedItem]:
        """
        Re-order/re-score *items* for *query_text*.

        Args:
            query_text: The original student question.
            items: The Retriever's initial vector-similarity-ranked results,
                in rank order.

        Returns:
            A list of the same ``RetrievedItem``s (same length, same set of
            underlying CKOs), with ``rank`` — and optionally ``score`` —
            updated to reflect the new ordering.
        """
        ...
