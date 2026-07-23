"""Tests for ContentSimilarityDuplicateDetector (exact-checksum + near-duplicate CKO detection)."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.acquisition.validation.cko_duplicates import (
    ContentSimilarityDuplicateDetector,
    compute_content_checksum,
)
from app.knowledge.objects.factory import CKORepository
from app.knowledge.schemas.cko import CanonicalKnowledgeObject

SAMPLES_DIR = Path(__file__).parent.parent.parent / "app" / "knowledge" / "objects" / "samples"


@pytest.fixture()
def sample_ckos() -> list[CanonicalKnowledgeObject]:
    return CKORepository.from_directory(SAMPLES_DIR).list_all()


@pytest.fixture()
def one_cko(sample_ckos: list[CanonicalKnowledgeObject]) -> CanonicalKnowledgeObject:
    return sample_ckos[0]


def _clone_with_new_id(cko: CanonicalKnowledgeObject, new_id: str) -> CanonicalKnowledgeObject:
    return cko.model_copy(update={"metadata": cko.metadata.model_copy(update={"id": new_id})})


class TestComputeContentChecksum:
    def test_identical_content_has_identical_checksum(self, one_cko: CanonicalKnowledgeObject) -> None:
        clone = _clone_with_new_id(one_cko, "different-id")
        assert compute_content_checksum(one_cko) == compute_content_checksum(clone)

    def test_different_content_has_different_checksum(self, sample_ckos: list[CanonicalKnowledgeObject]) -> None:
        assert compute_content_checksum(sample_ckos[0]) != compute_content_checksum(sample_ckos[1])


class TestContentSimilarityDuplicateDetector:
    def test_no_existing_ckos_means_no_duplicate(self, one_cko: CanonicalKnowledgeObject) -> None:
        detector = ContentSimilarityDuplicateDetector()
        assert detector.find_duplicate(one_cko, []) is None

    def test_distinct_ckos_are_not_duplicates(self, sample_ckos: list[CanonicalKnowledgeObject]) -> None:
        detector = ContentSimilarityDuplicateDetector()
        finding = detector.find_duplicate(sample_ckos[0], [sample_ckos[1]])
        assert finding is None

    def test_exact_content_clone_is_an_exact_checksum_duplicate(self, one_cko: CanonicalKnowledgeObject) -> None:
        clone = _clone_with_new_id(one_cko, "clone-id")
        detector = ContentSimilarityDuplicateDetector()

        finding = detector.find_duplicate(clone, [one_cko])

        assert finding is not None
        assert finding.kind == "exact_checksum"
        assert finding.similarity == 1.0
        assert finding.matched_cko_id == one_cko.cko_id
        assert finding.candidate_cko_id == clone.cko_id

    def test_self_comparison_is_skipped(self, one_cko: CanonicalKnowledgeObject) -> None:
        detector = ContentSimilarityDuplicateDetector()
        assert detector.find_duplicate(one_cko, [one_cko]) is None

    def test_slightly_modified_text_is_a_near_duplicate(self, one_cko: CanonicalKnowledgeObject) -> None:
        first_block = one_cko.knowledge_content[0]
        modified_block = first_block.model_copy(update={"body": first_block.body + " Extra sentence appended."})
        near_dup = one_cko.model_copy(
            update={
                "metadata": one_cko.metadata.model_copy(update={"id": "near-dup-id"}),
                "knowledge_content": [modified_block, *one_cko.knowledge_content[1:]],
            }
        )
        detector = ContentSimilarityDuplicateDetector(near_duplicate_threshold=0.85)

        finding = detector.find_duplicate(near_dup, [one_cko])

        assert finding is not None
        assert finding.kind == "near_duplicate"
        assert 0.85 <= finding.similarity < 1.0

    def test_threshold_controls_sensitivity(self, sample_ckos: list[CanonicalKnowledgeObject]) -> None:
        strict_detector = ContentSimilarityDuplicateDetector(near_duplicate_threshold=0.999)
        finding = strict_detector.find_duplicate(sample_ckos[0], [sample_ckos[1]])
        assert finding is None
