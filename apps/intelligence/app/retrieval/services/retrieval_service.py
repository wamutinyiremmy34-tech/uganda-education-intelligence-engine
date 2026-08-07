"""
RetrievalService — indexes CKOs into the vector store and exposes
retrieval, without callers needing to wire embeddings, the vector store,
and the Retriever together themselves.

Holds the single mapping from a CKO's curriculum placement to vector store
metadata (``cko_to_metadata``) — keeping it in one place guarantees the
Retriever's ``SearchFilter``-based pre-filtering and the indexing metadata
always agree on field names (see ``Retriever._filters_to_where``).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.retrieval.embeddings.base import BaseEmbeddingProvider
from app.retrieval.models.models import RetrievalQuery, RetrievalResult, VectorDocument
from app.retrieval.retriever.retriever import Retriever
from app.retrieval.vectorstore.base import BaseVectorStore
from app.retrieval.vectorstore.exceptions import DuplicateVectorError

DEFAULT_COLLECTION_NAME = "canonical_knowledge_objects"


@dataclass(frozen=True)
class IndexBatchResult:
    """
    Outcome of ``RetrievalService.index_many_tolerant`` — unlike
    ``index_many``, never raises; every CKO ends up in exactly one of
    ``indexed_ids``, ``embedding_failed``, or ``indexing_failed``.
    """

    indexed_ids: list[str] = field(default_factory=list)
    embedding_failed: dict[str, str] = field(default_factory=dict)
    indexing_failed: dict[str, str] = field(default_factory=dict)


def cko_to_metadata(cko: CanonicalKnowledgeObject) -> dict[str, str]:
    """
    The single mapping from a CKO's curriculum placement to vector store
    metadata. Field names match ``SearchFilter`` exactly.
    """
    metadata: dict[str, str] = {
        "subject_area": cko.subject.subject_area.value,
        "education_level": cko.subject.education_level.level.value,
        "grade_or_year": cko.subject.education_level.grade_or_year,
        "topic_code": cko.topic.code,
    }
    if cko.metadata.curriculum_version_id is not None:
        metadata["curriculum_version_id"] = cko.metadata.curriculum_version_id
    if cko.metadata.source is not None:
        metadata["document_source"] = cko.metadata.source
    return metadata


class RetrievalService:
    """
    High-level facade: index ``CanonicalKnowledgeObject``s and retrieve
    against them.
    """

    def __init__(
        self,
        embedding_provider: BaseEmbeddingProvider,
        vector_store: BaseVectorStore,
        knowledge_repository: KnowledgeRepository,
        collection_name: str = DEFAULT_COLLECTION_NAME,
    ) -> None:
        self._embeddings = embedding_provider
        self._vector_store = vector_store
        self._repository = knowledge_repository
        self._collection_name = collection_name
        self._vector_store.create_collection(collection_name)
        self._retriever = Retriever(
            embedding_provider=embedding_provider,
            vector_store=vector_store,
            knowledge_repository=knowledge_repository,
            collection_name=collection_name,
        )

    def index_cko(self, cko: CanonicalKnowledgeObject) -> None:
        """
        Embed and index one CKO for retrieval.

        Raises:
            DuplicateVectorError: If this CKO's id is already indexed — call
                ``reindex_cko`` to update an existing entry instead.
        """
        self._vector_store.add_documents(self._collection_name, [self._to_document(cko)])

    def index_many(self, ckos: list[CanonicalKnowledgeObject]) -> None:
        """
        Embed and index many CKOs in one batch call — one embedding-model
        call for every text, rather than one call per CKO.

        Raises:
            DuplicateVectorError: If any CKO id is already indexed.
        """
        if not ckos:
            return
        embeddings = self._embeddings.embed_documents([cko.to_retrieval_text() for cko in ckos])
        documents = [
            VectorDocument(
                id=cko.cko_id,
                text=embedding.text,
                embedding=embedding.vector,
                metadata=cko_to_metadata(cko),
            )
            for cko, embedding in zip(ckos, embeddings, strict=True)
        ]
        self._vector_store.add_documents(self._collection_name, documents)

    def index_many_tolerant(self, ckos: list[CanonicalKnowledgeObject]) -> IndexBatchResult:
        """
        Like ``index_many``, but never raises — for bulk imports where one
        bad CKO must not sink an entire batch's embedding/indexing.

        Embeds the whole batch in one ``embed_documents`` call (the
        expensive part, always fully batched); if that call itself raises,
        every CKO in the batch is recorded under ``embedding_failed``. If
        the subsequent ``add_documents`` call raises ``DuplicateVectorError``,
        exactly the colliding ids (from ``exc.ids``) are recorded under
        ``indexing_failed`` and the remainder is retried as one batch. Any
        other exception (from the first attempt or the retry) falls back to
        indexing the remaining documents one at a time, isolating exactly
        which one is broken — embeddings are never recomputed in this
        fallback path.
        """
        if not ckos:
            return IndexBatchResult()

        try:
            embeddings = self._embeddings.embed_documents([cko.to_retrieval_text() for cko in ckos])
        except Exception as exc:  # deliberately tolerant: isolate a whole-batch embedding failure
            return IndexBatchResult(embedding_failed={cko.cko_id: str(exc) for cko in ckos})

        documents = [
            VectorDocument(id=cko.cko_id, text=embedding.text, embedding=embedding.vector, metadata=cko_to_metadata(cko))
            for cko, embedding in zip(ckos, embeddings, strict=True)
        ]

        try:
            self._vector_store.add_documents(self._collection_name, documents)
            return IndexBatchResult(indexed_ids=[doc.id for doc in documents])
        except DuplicateVectorError as exc:
            colliding_ids = set(exc.ids)
            indexing_failed = {doc_id: "already indexed in the vector store" for doc_id in colliding_ids}
            remaining = [doc for doc in documents if doc.id not in colliding_ids]
            indexed_ids, per_item_failed = self._index_one_by_one(remaining)
            indexing_failed.update(per_item_failed)
            return IndexBatchResult(indexed_ids=indexed_ids, indexing_failed=indexing_failed)
        except Exception:  # deliberately tolerant: fall back to per-item isolation
            indexed_ids, indexing_failed = self._index_one_by_one(documents)
            return IndexBatchResult(indexed_ids=indexed_ids, indexing_failed=indexing_failed)

    def _index_one_by_one(self, documents: list[VectorDocument]) -> tuple[list[str], dict[str, str]]:
        indexed_ids: list[str] = []
        failed: dict[str, str] = {}
        for doc in documents:
            try:
                self._vector_store.add_documents(self._collection_name, [doc])
                indexed_ids.append(doc.id)
            except Exception as exc:  # deliberately tolerant: isolate exactly this one document
                failed[doc.id] = str(exc)
        return indexed_ids, failed

    def reindex_cko(self, cko: CanonicalKnowledgeObject) -> None:
        """
        Re-embed and overwrite an already-indexed CKO.

        Raises:
            VectorNotFoundError: If this CKO id was never indexed — call
                ``index_cko`` to create it first.
        """
        self._vector_store.update_documents(self._collection_name, [self._to_document(cko)])

    def remove_cko(self, cko_id: str) -> None:
        """Remove a CKO from the index. Idempotent — absent ids are a no-op."""
        self._vector_store.delete_documents(self._collection_name, [cko_id])

    def retrieve(self, query: RetrievalQuery) -> RetrievalResult:
        """Retrieve the top-k CKOs most relevant to *query*."""
        return self._retriever.retrieve(query)

    def count(self) -> int:
        """Number of CKOs currently indexed."""
        return self._vector_store.count(self._collection_name)

    def is_indexed(self, cko_id: str) -> bool:
        """True if *cko_id* currently has a vector in the collection."""
        return cko_id in self._vector_store.get_ids(self._collection_name, [cko_id])

    @property
    def collection_name(self) -> str:
        """The vector store collection this service indexes into."""
        return self._collection_name

    def _to_document(self, cko: CanonicalKnowledgeObject) -> VectorDocument:
        embedding = self._embeddings.embed_documents([cko.to_retrieval_text()])[0]
        return VectorDocument(
            id=cko.cko_id,
            text=embedding.text,
            embedding=embedding.vector,
            metadata=cko_to_metadata(cko),
        )
