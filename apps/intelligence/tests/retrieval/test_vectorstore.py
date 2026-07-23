"""
Tests for ChromaVectorStore: collection lifecycle, insertion, duplicate
handling, update, delete, search (including metadata filtering), and count —
against the real chromadb package (no mocking of Chroma itself).
"""

from __future__ import annotations

import pytest

from app.retrieval.models.models import VectorDocument
from app.retrieval.vectorstore.chroma import ChromaVectorStore
from app.retrieval.vectorstore.exceptions import (
    CollectionNotFoundError,
    DuplicateVectorError,
    VectorNotFoundError,
)


def _doc(id_: str, embedding: list[float], **metadata: str) -> VectorDocument:
    return VectorDocument(id=id_, text=f"text for {id_}", embedding=embedding, metadata=metadata)


class TestCreateCollection:
    def test_creating_twice_is_idempotent(self, chroma_store: ChromaVectorStore) -> None:
        chroma_store.create_collection("ckos")
        chroma_store.create_collection("ckos")  # must not raise

        assert chroma_store.count("ckos") == 0

    def test_operations_on_an_uncreated_collection_raise_not_found(
        self, chroma_store: ChromaVectorStore
    ) -> None:
        with pytest.raises(CollectionNotFoundError):
            chroma_store.count("never-created")


class TestAddDocuments:
    def test_added_documents_are_retrievable_via_search(
        self, chroma_store: ChromaVectorStore
    ) -> None:
        chroma_store.create_collection("ckos")
        chroma_store.add_documents("ckos", [_doc("a", [1.0, 0.0, 0.0])])

        results = chroma_store.search("ckos", query_embedding=[1.0, 0.0, 0.0], top_k=1)

        assert len(results) == 1
        assert results[0].id == "a"

    def test_empty_list_is_a_no_op(self, chroma_store: ChromaVectorStore) -> None:
        chroma_store.create_collection("ckos")
        chroma_store.add_documents("ckos", [])
        assert chroma_store.count("ckos") == 0

    def test_count_reflects_number_added(self, chroma_store: ChromaVectorStore) -> None:
        chroma_store.create_collection("ckos")
        chroma_store.add_documents(
            "ckos", [_doc("a", [1.0, 0.0, 0.0]), _doc("b", [0.0, 1.0, 0.0])]
        )
        assert chroma_store.count("ckos") == 2


class TestDuplicateHandling:
    def test_adding_an_existing_id_raises(self, chroma_store: ChromaVectorStore) -> None:
        chroma_store.create_collection("ckos")
        chroma_store.add_documents("ckos", [_doc("a", [1.0, 0.0, 0.0])])

        with pytest.raises(DuplicateVectorError, match="a"):
            chroma_store.add_documents("ckos", [_doc("a", [0.0, 1.0, 0.0])])

    def test_duplicate_add_does_not_modify_the_existing_document(
        self, chroma_store: ChromaVectorStore
    ) -> None:
        chroma_store.create_collection("ckos")
        chroma_store.add_documents("ckos", [_doc("a", [1.0, 0.0, 0.0])])

        with pytest.raises(DuplicateVectorError):
            chroma_store.add_documents("ckos", [_doc("a", [0.0, 1.0, 0.0], subject="changed")])

        assert chroma_store.count("ckos") == 1
        result = chroma_store.search("ckos", query_embedding=[1.0, 0.0, 0.0], top_k=1)
        assert result[0].metadata == {}

    def test_partial_duplicate_batch_reports_only_the_colliding_ids(
        self, chroma_store: ChromaVectorStore
    ) -> None:
        chroma_store.create_collection("ckos")
        chroma_store.add_documents("ckos", [_doc("a", [1.0, 0.0, 0.0])])

        with pytest.raises(DuplicateVectorError) as exc_info:
            chroma_store.add_documents(
                "ckos", [_doc("a", [1.0, 0.0, 0.0]), _doc("c", [0.0, 0.0, 1.0])]
            )
        assert exc_info.value.ids == ["a"]


class TestUpdateDocuments:
    def test_update_changes_the_stored_embedding_and_text(
        self, chroma_store: ChromaVectorStore
    ) -> None:
        chroma_store.create_collection("ckos")
        chroma_store.add_documents("ckos", [_doc("a", [1.0, 0.0, 0.0])])

        chroma_store.update_documents(
            "ckos", [VectorDocument(id="a", text="updated text", embedding=[0.0, 1.0, 0.0])]
        )

        result = chroma_store.search("ckos", query_embedding=[0.0, 1.0, 0.0], top_k=1)
        assert result[0].text == "updated text"

    def test_update_of_unknown_id_raises_not_found(
        self, chroma_store: ChromaVectorStore
    ) -> None:
        chroma_store.create_collection("ckos")

        with pytest.raises(VectorNotFoundError, match="zzz"):
            chroma_store.update_documents("ckos", [_doc("zzz", [1.0, 0.0, 0.0])])


class TestDeleteDocuments:
    def test_delete_removes_the_document(self, chroma_store: ChromaVectorStore) -> None:
        chroma_store.create_collection("ckos")
        chroma_store.add_documents("ckos", [_doc("a", [1.0, 0.0, 0.0])])

        chroma_store.delete_documents("ckos", ["a"])

        assert chroma_store.count("ckos") == 0

    def test_delete_of_unknown_id_is_idempotent(self, chroma_store: ChromaVectorStore) -> None:
        chroma_store.create_collection("ckos")
        chroma_store.delete_documents("ckos", ["does-not-exist"])  # must not raise


class TestSearch:
    def test_returns_results_ordered_most_similar_first(
        self, chroma_store: ChromaVectorStore
    ) -> None:
        chroma_store.create_collection("ckos")
        chroma_store.add_documents(
            "ckos",
            [
                _doc("close", [0.9, 0.1, 0.0]),
                _doc("far", [0.0, 0.0, 1.0]),
            ],
        )

        results = chroma_store.search("ckos", query_embedding=[1.0, 0.0, 0.0], top_k=2)

        assert [r.id for r in results] == ["close", "far"]
        assert results[0].score > results[1].score

    def test_identical_vector_scores_close_to_one(self, chroma_store: ChromaVectorStore) -> None:
        chroma_store.create_collection("ckos")
        chroma_store.add_documents("ckos", [_doc("a", [1.0, 0.0, 0.0])])

        result = chroma_store.search("ckos", query_embedding=[1.0, 0.0, 0.0], top_k=1)

        assert result[0].score == pytest.approx(1.0, abs=1e-6)

    def test_metadata_filter_restricts_results(self, chroma_store: ChromaVectorStore) -> None:
        chroma_store.create_collection("ckos")
        chroma_store.add_documents(
            "ckos",
            [
                _doc("math", [1.0, 0.0, 0.0], subject="mathematics"),
                _doc("eng", [1.0, 0.0, 0.0], subject="english"),
            ],
        )

        results = chroma_store.search(
            "ckos", query_embedding=[1.0, 0.0, 0.0], top_k=5, where={"subject": "mathematics"}
        )

        assert [r.id for r in results] == ["math"]

    def test_multi_key_metadata_filter(self, chroma_store: ChromaVectorStore) -> None:
        chroma_store.create_collection("ckos")
        chroma_store.add_documents(
            "ckos",
            [
                _doc("match", [1.0, 0.0, 0.0], subject="mathematics", grade="p5"),
                _doc("wrong_grade", [1.0, 0.0, 0.0], subject="mathematics", grade="p6"),
            ],
        )

        results = chroma_store.search(
            "ckos",
            query_embedding=[1.0, 0.0, 0.0],
            top_k=5,
            where={"subject": "mathematics", "grade": "p5"},
        )

        assert [r.id for r in results] == ["match"]

    def test_search_on_missing_collection_raises(self, chroma_store: ChromaVectorStore) -> None:
        with pytest.raises(CollectionNotFoundError):
            chroma_store.search("never-created", query_embedding=[1.0, 0.0, 0.0])
