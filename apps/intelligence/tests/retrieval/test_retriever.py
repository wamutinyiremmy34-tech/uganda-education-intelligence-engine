"""
Tests for Retriever — orchestration of embedding + vector search + CKO
resolution. Uses the fast FakeEmbeddingProvider (not the real model) since
these tests are about wiring/orchestration, not semantic accuracy (see
test_embeddings.py and test_retrieval_service.py::TestRetrievalAccuracy for
that).
"""

from __future__ import annotations

from app.knowledge.repository.memory.repository import InMemoryKnowledgeRepository
from app.knowledge.repository.models.models import SearchFilter
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.schemas.enums import SubjectArea
from app.retrieval.models.models import RetrievalQuery, VectorDocument
from app.retrieval.retriever.retriever import Retriever
from app.retrieval.vectorstore.chroma import ChromaVectorStore
from tests.retrieval.conftest import FakeEmbeddingProvider

COLLECTION = "test-collection"


def _index(
    vector_store: ChromaVectorStore,
    embeddings: FakeEmbeddingProvider,
    ckos: list[CanonicalKnowledgeObject],
) -> None:
    vector_store.create_collection(COLLECTION)
    texts = [cko.to_retrieval_text() for cko in ckos]
    vectors = embeddings.embed_documents(texts)
    documents = [
        VectorDocument(
            id=cko.cko_id,
            text=embedding.text,
            embedding=embedding.vector,
            metadata={"subject_area": cko.subject.subject_area.value},
        )
        for cko, embedding in zip(ckos, vectors, strict=True)
    ]
    vector_store.add_documents(COLLECTION, documents)


class TestRetrieve:
    def test_returns_matching_ckos_ranked_from_one(
        self,
        chroma_store: ChromaVectorStore,
        fake_embedding_provider: FakeEmbeddingProvider,
        sample_ckos: list[CanonicalKnowledgeObject],
    ) -> None:
        repository = InMemoryKnowledgeRepository()
        for cko in sample_ckos:
            repository.save(cko)
        _index(chroma_store, fake_embedding_provider, sample_ckos)

        retriever = Retriever(
            embedding_provider=fake_embedding_provider,
            vector_store=chroma_store,
            knowledge_repository=repository,
            collection_name=COLLECTION,
        )

        result = retriever.retrieve(RetrievalQuery(text="Explain photosynthesis in plants", top_k=3))

        expected_top_match = next(
            c for c in sample_ckos if "photosynthesis" in c.to_retrieval_text().lower()
        )

        assert result.query_text == "Explain photosynthesis in plants"
        assert len(result.items) > 0
        assert [item.rank for item in result.items] == list(range(1, len(result.items) + 1))
        assert result.items[0].cko.cko_id == expected_top_match.cko_id

    def test_result_items_carry_score_and_metadata(
        self,
        chroma_store: ChromaVectorStore,
        fake_embedding_provider: FakeEmbeddingProvider,
        sample_ckos: list[CanonicalKnowledgeObject],
    ) -> None:
        repository = InMemoryKnowledgeRepository()
        for cko in sample_ckos:
            repository.save(cko)
        _index(chroma_store, fake_embedding_provider, sample_ckos)

        retriever = Retriever(
            embedding_provider=fake_embedding_provider,
            vector_store=chroma_store,
            knowledge_repository=repository,
            collection_name=COLLECTION,
        )

        result = retriever.retrieve(RetrievalQuery(text="fraction", top_k=1))

        assert len(result.items) == 1
        item = result.items[0]
        assert isinstance(item.score, float)
        assert "subject_area" in item.metadata

    def test_stale_vector_match_is_skipped_not_raised(
        self,
        chroma_store: ChromaVectorStore,
        fake_embedding_provider: FakeEmbeddingProvider,
        sample_ckos: list[CanonicalKnowledgeObject],
    ) -> None:
        repository = InMemoryKnowledgeRepository()
        for cko in sample_ckos:
            repository.save(cko)
        _index(chroma_store, fake_embedding_provider, sample_ckos)

        # Simulate an index entry whose CKO has since been removed from the repository.
        stale_id = sample_ckos[0].cko_id
        repository.delete(stale_id)

        retriever = Retriever(
            embedding_provider=fake_embedding_provider,
            vector_store=chroma_store,
            knowledge_repository=repository,
            collection_name=COLLECTION,
        )

        result = retriever.retrieve(RetrievalQuery(text="anything", top_k=len(sample_ckos)))

        assert stale_id not in {item.cko.cko_id for item in result.items}
        # rank stays a contiguous 1..N sequence even though one match was dropped.
        assert [item.rank for item in result.items] == list(range(1, len(result.items) + 1))
        # candidates_searched reflects the raw vector-store match count, including the stale one.
        assert result.candidates_searched == len(sample_ckos)

    def test_filters_restrict_results_to_matching_subject(
        self,
        chroma_store: ChromaVectorStore,
        fake_embedding_provider: FakeEmbeddingProvider,
        sample_ckos: list[CanonicalKnowledgeObject],
    ) -> None:
        repository = InMemoryKnowledgeRepository()
        for cko in sample_ckos:
            repository.save(cko)
        _index(chroma_store, fake_embedding_provider, sample_ckos)

        retriever = Retriever(
            embedding_provider=fake_embedding_provider,
            vector_store=chroma_store,
            knowledge_repository=repository,
            collection_name=COLLECTION,
        )

        result = retriever.retrieve(
            RetrievalQuery(
                text="anything at all",
                top_k=10,
                filters=SearchFilter(subject_area=SubjectArea.MATHEMATICS),
            )
        )

        assert all(
            item.cko.subject.subject_area == SubjectArea.MATHEMATICS for item in result.items
        )

    def test_empty_collection_returns_empty_result(
        self, chroma_store: ChromaVectorStore, fake_embedding_provider: FakeEmbeddingProvider
    ) -> None:
        chroma_store.create_collection(COLLECTION)
        repository = InMemoryKnowledgeRepository()

        retriever = Retriever(
            embedding_provider=fake_embedding_provider,
            vector_store=chroma_store,
            knowledge_repository=repository,
            collection_name=COLLECTION,
        )

        result = retriever.retrieve(RetrievalQuery(text="anything"))

        assert result.is_empty
        assert result.candidates_searched == 0
