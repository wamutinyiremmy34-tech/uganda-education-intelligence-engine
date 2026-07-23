"""
Retriever — student question -> embedding generation -> vector similarity
search -> top-k Canonical Knowledge Objects.

Ties an injected embedding provider, vector store, and Knowledge Repository
together. No LLM is called anywhere in this flow, and no reranking happens
here either — this is pure vector-similarity retrieval (see
``app.retrieval.ranking`` for where reranking will plug in later).
"""

from __future__ import annotations

from typing import Any

from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.knowledge.repository.models.models import SearchFilter
from app.retrieval.embeddings.base import BaseEmbeddingProvider
from app.retrieval.models.models import RetrievalQuery, RetrievalResult, RetrievedItem
from app.retrieval.vectorstore.base import BaseVectorStore
from app.utils.logging import get_logger

logger = get_logger(__name__)


class Retriever:
    """
    Answers "given this student question, which CKOs are most relevant?"

    Flow::

        query.text -> embedding_provider.embed_text(query.text)
                   -> vector_store.search(collection, embedding, top_k, where)
                   -> knowledge_repository.get_by_id(match.id) for each match
                   -> RetrievalResult
    """

    def __init__(
        self,
        embedding_provider: BaseEmbeddingProvider,
        vector_store: BaseVectorStore,
        knowledge_repository: KnowledgeRepository,
        collection_name: str,
    ) -> None:
        self._embeddings = embedding_provider
        self._vector_store = vector_store
        self._repository = knowledge_repository
        self._collection_name = collection_name

    def retrieve(self, query: RetrievalQuery) -> RetrievalResult:
        """
        Retrieve the top-k CKOs most similar to *query.text*.

        A vector match whose id no longer resolves to a stored CKO (e.g.
        the CKO was deleted from the repository after being indexed) is
        skipped with a warning rather than raising — a single stale index
        entry should not break retrieval for everything else.
        """
        embedding = self._embeddings.embed_text(query.text)

        where = _filters_to_where(query.filters) if query.filters is not None else None

        matches = self._vector_store.search(
            collection_name=self._collection_name,
            query_embedding=embedding.vector,
            top_k=query.top_k,
            where=where,
        )

        resolved = []
        for match in matches:
            cko = self._repository.get_by_id(match.id)
            if cko is None:
                logger.warning(
                    "retriever.stale_match",
                    cko_id=match.id,
                    collection=self._collection_name,
                )
                continue
            resolved.append((match, cko))

        items = [
            RetrievedItem(cko=cko, score=match.score, rank=rank, metadata=match.metadata)
            for rank, (match, cko) in enumerate(resolved, start=1)
        ]

        return RetrievalResult(
            query_text=query.text,
            items=items,
            candidates_searched=len(matches),
        )


def _filters_to_where(filters: SearchFilter) -> dict[str, Any] | None:
    """
    Translate a ``SearchFilter`` into a flat metadata-equality dict for
    vector store pre-filtering.

    Only fields that are set are included; enum fields use their ``.value``
    so they match the plain strings stored as metadata by whatever indexed
    the collection (see ``RetrievalService.cko_to_metadata``, which uses
    the exact same field names).
    """
    where: dict[str, Any] = {}
    if filters.subject_area is not None:
        where["subject_area"] = filters.subject_area.value
    if filters.education_level is not None:
        where["education_level"] = filters.education_level.value
    if filters.grade_or_year is not None:
        where["grade_or_year"] = filters.grade_or_year
    if filters.topic_code is not None:
        where["topic_code"] = filters.topic_code
    if filters.curriculum_version_id is not None:
        where["curriculum_version_id"] = filters.curriculum_version_id
    if filters.document_source is not None:
        where["document_source"] = filters.document_source
    return where or None
