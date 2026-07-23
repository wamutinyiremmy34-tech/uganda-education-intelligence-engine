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

from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.retrieval.embeddings.base import BaseEmbeddingProvider
from app.retrieval.models.models import RetrievalQuery, RetrievalResult, VectorDocument
from app.retrieval.retriever.retriever import Retriever
from app.retrieval.vectorstore.base import BaseVectorStore

DEFAULT_COLLECTION_NAME = "canonical_knowledge_objects"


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

    def _to_document(self, cko: CanonicalKnowledgeObject) -> VectorDocument:
        embedding = self._embeddings.embed_documents([cko.to_retrieval_text()])[0]
        return VectorDocument(
            id=cko.cko_id,
            text=embedding.text,
            embedding=embedding.vector,
            metadata=cko_to_metadata(cko),
        )
