"""
Integration test for AcquisitionProcessor's embedding wiring: when a
RetrievalService is injected, mark_embedded() indexes every generated CKO
into it (the "Embedding Generation -> ChromaDB" pipeline steps) — using
real ChromaDB (ephemeral, tmp_path-backed) and a fake, instant embedding
provider so this stays fast while still exercising the real
RetrievalService/ChromaVectorStore code paths.
"""

from __future__ import annotations

from pathlib import Path

from app.acquisition.models.lifecycle import LifecycleState
from app.acquisition.processing.processor import AcquisitionProcessor
from app.knowledge.repository.memory.repository import InMemoryKnowledgeRepository
from app.retrieval.models.models import RetrievalQuery
from app.retrieval.services.retrieval_service import RetrievalService
from app.retrieval.vectorstore.chroma import ChromaVectorStore
from tests.retrieval.conftest import FakeEmbeddingProvider


class TestAcquisitionProcessorEmbeddingWiring:
    def test_mark_embedded_indexes_generated_ckos_into_retrieval(
        self, mathematics_syllabus_file: Path, tmp_path: Path
    ) -> None:
        knowledge_repository = InMemoryKnowledgeRepository()
        retrieval_service = RetrievalService(
            embedding_provider=FakeEmbeddingProvider(),
            vector_store=ChromaVectorStore(tmp_path / "chroma"),
            knowledge_repository=knowledge_repository,
        )
        processor = AcquisitionProcessor(
            knowledge_repository=knowledge_repository, retrieval_service=retrieval_service
        )

        job = processor.process(mathematics_syllabus_file)
        processor.approve(job.job_id)
        embedded = processor.mark_embedded(job.job_id)

        assert embedded.status == LifecycleState.EMBEDDED
        assert retrieval_service.count() == len(job.generated_ckos)

    def test_indexed_ckos_are_actually_retrievable(self, mathematics_syllabus_file: Path, tmp_path: Path) -> None:
        knowledge_repository = InMemoryKnowledgeRepository()
        retrieval_service = RetrievalService(
            embedding_provider=FakeEmbeddingProvider(),
            vector_store=ChromaVectorStore(tmp_path / "chroma"),
            knowledge_repository=knowledge_repository,
        )
        processor = AcquisitionProcessor(
            knowledge_repository=knowledge_repository, retrieval_service=retrieval_service
        )

        job = processor.process(mathematics_syllabus_file)
        processor.approve(job.job_id)
        processor.mark_embedded(job.job_id)

        result = retrieval_service.retrieve(RetrievalQuery(text="fraction", top_k=5))

        assert not result.is_empty

    def test_without_a_retrieval_service_mark_embedded_only_advances_state(
        self, mathematics_syllabus_file: Path
    ) -> None:
        processor = AcquisitionProcessor()
        job = processor.process(mathematics_syllabus_file)
        processor.approve(job.job_id)

        embedded = processor.mark_embedded(job.job_id)

        assert embedded.status == LifecycleState.EMBEDDED

    def test_mark_embedded_of_a_job_with_no_generated_ckos_does_not_call_retrieval(
        self, tmp_path: Path
    ) -> None:
        from app.acquisition.models.models import AcquisitionJob, UploadedDocument

        knowledge_repository = InMemoryKnowledgeRepository()
        retrieval_service = RetrievalService(
            embedding_provider=FakeEmbeddingProvider(),
            vector_store=ChromaVectorStore(tmp_path / "chroma"),
            knowledge_repository=knowledge_repository,
        )
        processor = AcquisitionProcessor(
            knowledge_repository=knowledge_repository, retrieval_service=retrieval_service
        )
        upload = UploadedDocument(
            original_filename="doc.txt", stored_path="/tmp/doc.txt", checksum="x", size_bytes=1
        )
        job = processor.job_repository.create(
            AcquisitionJob(upload=upload, status=LifecycleState.APPROVED)
        )

        processor.mark_embedded(job.job_id)

        assert retrieval_service.count() == 0
