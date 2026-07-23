"""
Tests for RetrievalService — indexing (single/batch/reindex/remove) and
retrieval, plus a dedicated retrieval-accuracy suite using the real
BAAI/bge-small-en-v1.5 model against the bundled CKO sample fixtures.
"""

from __future__ import annotations

import pytest

from app.knowledge.repository.memory.repository import InMemoryKnowledgeRepository
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.retrieval.embeddings.base import BaseEmbeddingProvider
from app.retrieval.models.models import RetrievalQuery
from app.retrieval.services.retrieval_service import RetrievalService, cko_to_metadata
from app.retrieval.vectorstore.chroma import ChromaVectorStore
from app.retrieval.vectorstore.exceptions import DuplicateVectorError, VectorNotFoundError
from tests.retrieval.conftest import FakeEmbeddingProvider


class TestCkoToMetadata:
    def test_includes_curriculum_placement_fields(
        self, sample_ckos: list[CanonicalKnowledgeObject]
    ) -> None:
        cko = sample_ckos[0]

        metadata = cko_to_metadata(cko)

        assert metadata["subject_area"] == cko.subject.subject_area.value
        assert metadata["grade_or_year"] == cko.subject.education_level.grade_or_year
        assert metadata["topic_code"] == cko.topic.code

    def test_omits_curriculum_version_id_when_unset(
        self, sample_ckos: list[CanonicalKnowledgeObject]
    ) -> None:
        cko = sample_ckos[0]
        assert cko.metadata.curriculum_version_id is None

        assert "curriculum_version_id" not in cko_to_metadata(cko)


class TestIndexing:
    def test_index_cko_makes_it_retrievable(
        self,
        chroma_store: ChromaVectorStore,
        fake_embedding_provider: FakeEmbeddingProvider,
        sample_ckos: list[CanonicalKnowledgeObject],
    ) -> None:
        repository = InMemoryKnowledgeRepository()
        for cko in sample_ckos:
            repository.save(cko)
        service = RetrievalService(fake_embedding_provider, chroma_store, repository)

        service.index_cko(sample_ckos[0])

        assert service.count() == 1

    def test_index_cko_twice_raises_duplicate(
        self,
        chroma_store: ChromaVectorStore,
        fake_embedding_provider: FakeEmbeddingProvider,
        sample_ckos: list[CanonicalKnowledgeObject],
    ) -> None:
        repository = InMemoryKnowledgeRepository()
        repository.save(sample_ckos[0])
        service = RetrievalService(fake_embedding_provider, chroma_store, repository)
        service.index_cko(sample_ckos[0])

        with pytest.raises(DuplicateVectorError):
            service.index_cko(sample_ckos[0])

    def test_index_many_indexes_every_cko_in_one_batch(
        self,
        chroma_store: ChromaVectorStore,
        fake_embedding_provider: FakeEmbeddingProvider,
        sample_ckos: list[CanonicalKnowledgeObject],
    ) -> None:
        repository = InMemoryKnowledgeRepository()
        for cko in sample_ckos:
            repository.save(cko)
        service = RetrievalService(fake_embedding_provider, chroma_store, repository)

        service.index_many(sample_ckos)

        assert service.count() == len(sample_ckos)

    def test_index_many_with_empty_list_is_a_no_op(
        self, chroma_store: ChromaVectorStore, fake_embedding_provider: FakeEmbeddingProvider
    ) -> None:
        repository = InMemoryKnowledgeRepository()
        service = RetrievalService(fake_embedding_provider, chroma_store, repository)

        service.index_many([])

        assert service.count() == 0

    def test_reindex_updates_an_already_indexed_cko(
        self,
        chroma_store: ChromaVectorStore,
        fake_embedding_provider: FakeEmbeddingProvider,
        sample_ckos: list[CanonicalKnowledgeObject],
    ) -> None:
        repository = InMemoryKnowledgeRepository()
        repository.save(sample_ckos[0])
        service = RetrievalService(fake_embedding_provider, chroma_store, repository)
        service.index_cko(sample_ckos[0])

        service.reindex_cko(sample_ckos[0])  # must not raise

        assert service.count() == 1

    def test_reindex_of_never_indexed_cko_raises_not_found(
        self,
        chroma_store: ChromaVectorStore,
        fake_embedding_provider: FakeEmbeddingProvider,
        sample_ckos: list[CanonicalKnowledgeObject],
    ) -> None:
        repository = InMemoryKnowledgeRepository()
        service = RetrievalService(fake_embedding_provider, chroma_store, repository)

        with pytest.raises(VectorNotFoundError):
            service.reindex_cko(sample_ckos[0])

    def test_remove_cko_takes_it_out_of_the_index(
        self,
        chroma_store: ChromaVectorStore,
        fake_embedding_provider: FakeEmbeddingProvider,
        sample_ckos: list[CanonicalKnowledgeObject],
    ) -> None:
        repository = InMemoryKnowledgeRepository()
        repository.save(sample_ckos[0])
        service = RetrievalService(fake_embedding_provider, chroma_store, repository)
        service.index_cko(sample_ckos[0])

        service.remove_cko(sample_ckos[0].cko_id)

        assert service.count() == 0

    def test_remove_of_unknown_id_is_idempotent(
        self, chroma_store: ChromaVectorStore, fake_embedding_provider: FakeEmbeddingProvider
    ) -> None:
        repository = InMemoryKnowledgeRepository()
        service = RetrievalService(fake_embedding_provider, chroma_store, repository)

        service.remove_cko("does-not-exist")  # must not raise


class TestRetrieve:
    def test_retrieve_delegates_to_the_retriever(
        self,
        chroma_store: ChromaVectorStore,
        fake_embedding_provider: FakeEmbeddingProvider,
        sample_ckos: list[CanonicalKnowledgeObject],
    ) -> None:
        repository = InMemoryKnowledgeRepository()
        for cko in sample_ckos:
            repository.save(cko)
        service = RetrievalService(fake_embedding_provider, chroma_store, repository)
        service.index_many(sample_ckos)

        result = service.retrieve(RetrievalQuery(text="fraction", top_k=2))

        assert len(result.items) <= 2
        assert result.query_text == "fraction"


class TestRetrievalAccuracy:
    """
    Real end-to-end accuracy: real embeddings (BAAI/bge-small-en-v1.5), real
    ChromaDB, real bundled CKO sample fixtures. No LLM, no answer
    generation — purely "does the right CKO come back first."
    """

    @pytest.fixture()
    def indexed_service(
        self,
        chroma_store: ChromaVectorStore,
        real_embedding_provider: BaseEmbeddingProvider,
        sample_ckos: list[CanonicalKnowledgeObject],
    ) -> RetrievalService:
        repository = InMemoryKnowledgeRepository()
        for cko in sample_ckos:
            repository.save(cko)
        service = RetrievalService(real_embedding_provider, chroma_store, repository)
        service.index_many(sample_ckos)
        return service

    def test_photosynthesis_question_ranks_the_photosynthesis_cko_first(
        self, indexed_service: RetrievalService
    ) -> None:
        result = indexed_service.retrieve(
            RetrievalQuery(text="How do plants make their own food using sunlight?", top_k=3)
        )

        assert "photosynthesis" in result.items[0].cko.topic.name.lower()

    def test_fractions_question_ranks_the_fractions_cko_first(
        self, indexed_service: RetrievalService
    ) -> None:
        result = indexed_service.retrieve(
            RetrievalQuery(text="How do I add two fractions with the same denominator?", top_k=3)
        )

        assert "fraction" in result.items[0].cko.topic.name.lower()

    def test_results_are_returned_in_descending_score_order(
        self, indexed_service: RetrievalService
    ) -> None:
        result = indexed_service.retrieve(
            RetrievalQuery(text="Explain computer hardware basics", top_k=5)
        )

        scores = [item.score for item in result.items]
        assert scores == sorted(scores, reverse=True)

    def test_filtering_to_a_subject_excludes_a_better_semantic_match_elsewhere(
        self, indexed_service: RetrievalService
    ) -> None:
        from app.knowledge.repository.models.models import SearchFilter
        from app.knowledge.schemas.enums import SubjectArea

        result = indexed_service.retrieve(
            RetrievalQuery(
                text="How do plants make their own food using sunlight?",
                top_k=5,
                filters=SearchFilter(subject_area=SubjectArea.MATHEMATICS),
            )
        )

        assert all(item.cko.subject.subject_area == SubjectArea.MATHEMATICS for item in result.items)
