"""
Shared contract tests for KnowledgeRepository implementations.

Every test in this file runs against BOTH InMemoryKnowledgeRepository and
FilesystemKnowledgeRepository via the parametrized ``repository`` fixture
(see conftest.py) — proving the two backends are genuinely interchangeable
through the shared interface, including CRUD, duplicate detection,
validation failures, and every find_by_* / search filter.
"""

from __future__ import annotations

import pytest

from app.knowledge.repository.exceptions.exceptions import (
    CKONotFoundError,
    CKOValidationError,
    DuplicateCKOError,
)
from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.knowledge.repository.models.models import SearchFilter
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.schemas.enums import SubjectArea

# ═══════════════════════════════════════════════════════════════════════════════
# CRUD
# ═══════════════════════════════════════════════════════════════════════════════


class TestSave:
    def test_save_returns_a_record_with_timestamps(
        self, repository: KnowledgeRepository, one_cko: CanonicalKnowledgeObject
    ) -> None:
        record = repository.save(one_cko)

        assert record.cko.cko_id == one_cko.cko_id
        assert record.stored_at == record.updated_at
        assert record.storage_version == 1

    def test_saved_cko_is_retrievable(
        self, repository: KnowledgeRepository, one_cko: CanonicalKnowledgeObject
    ) -> None:
        repository.save(one_cko)

        retrieved = repository.get_by_id(one_cko.cko_id)
        assert retrieved is not None
        assert retrieved.cko_id == one_cko.cko_id
        assert retrieved.display_title == one_cko.display_title


class TestGetById:
    def test_returns_none_for_unknown_id(self, repository: KnowledgeRepository) -> None:
        assert repository.get_by_id("does-not-exist") is None


class TestUpdate:
    def test_update_preserves_stored_at_and_bumps_version(
        self, repository: KnowledgeRepository, one_cko: CanonicalKnowledgeObject
    ) -> None:
        first = repository.save(one_cko)
        updated_cko = one_cko.model_copy(
            update={"metadata": one_cko.metadata.model_copy(update={"tags": ["revised"]})}
        )

        second = repository.update(updated_cko)

        assert second.storage_version == first.storage_version + 1
        assert second.stored_at == first.stored_at
        assert second.updated_at >= first.updated_at
        assert repository.get_by_id(one_cko.cko_id).metadata.tags == ["revised"]  # type: ignore[union-attr]

    def test_update_of_unknown_id_raises_not_found(
        self, repository: KnowledgeRepository, one_cko: CanonicalKnowledgeObject
    ) -> None:
        with pytest.raises(CKONotFoundError):
            repository.update(one_cko)


class TestDelete:
    def test_delete_returns_true_when_present(
        self, repository: KnowledgeRepository, one_cko: CanonicalKnowledgeObject
    ) -> None:
        repository.save(one_cko)
        assert repository.delete(one_cko.cko_id) is True
        assert repository.get_by_id(one_cko.cko_id) is None

    def test_delete_returns_false_when_absent(self, repository: KnowledgeRepository) -> None:
        assert repository.delete("does-not-exist") is False


class TestListExistsCount:
    def test_empty_repository(self, repository: KnowledgeRepository) -> None:
        assert repository.list() == []
        assert repository.count() == 0

    def test_after_saving_several(
        self, repository: KnowledgeRepository, sample_ckos: list[CanonicalKnowledgeObject]
    ) -> None:
        for cko in sample_ckos:
            repository.save(cko)

        assert repository.count() == len(sample_ckos)
        assert {c.cko_id for c in repository.list()} == {c.cko_id for c in sample_ckos}
        assert all(repository.exists(c.cko_id) for c in sample_ckos)
        assert repository.exists("does-not-exist") is False


# ═══════════════════════════════════════════════════════════════════════════════
# Duplicate detection
# ═══════════════════════════════════════════════════════════════════════════════


class TestDuplicateDetection:
    def test_saving_the_same_id_twice_raises(
        self, repository: KnowledgeRepository, one_cko: CanonicalKnowledgeObject
    ) -> None:
        repository.save(one_cko)

        with pytest.raises(DuplicateCKOError, match=one_cko.cko_id):
            repository.save(one_cko)

    def test_duplicate_save_does_not_corrupt_existing_record(
        self, repository: KnowledgeRepository, one_cko: CanonicalKnowledgeObject
    ) -> None:
        original = repository.save(one_cko)

        with pytest.raises(DuplicateCKOError):
            repository.save(one_cko)

        assert repository.count() == 1
        assert repository.get_by_id(one_cko.cko_id) is not None
        assert original.storage_version == 1


# ═══════════════════════════════════════════════════════════════════════════════
# Validation failures
# ═══════════════════════════════════════════════════════════════════════════════


class _AlwaysFailValidator:
    @staticmethod
    def validate(cko: CanonicalKnowledgeObject) -> list[str]:
        return [f"synthetic failure for {cko.cko_id}"]


class TestValidationFailures:
    def test_save_rejects_a_cko_the_validator_flags(
        self, tmp_path, one_cko: CanonicalKnowledgeObject
    ) -> None:
        from app.knowledge.repository.memory.repository import InMemoryKnowledgeRepository

        repo = InMemoryKnowledgeRepository(validate_fn=_AlwaysFailValidator.validate)

        with pytest.raises(CKOValidationError) as exc_info:
            repo.save(one_cko)

        assert "synthetic failure" in str(exc_info.value)
        assert repo.count() == 0

    def test_update_rejects_a_cko_the_validator_flags(
        self, one_cko: CanonicalKnowledgeObject
    ) -> None:
        from app.knowledge.repository.memory.repository import InMemoryKnowledgeRepository

        # Save with the real validator so the record legitimately exists,
        # then switch to a stub that always fails to isolate the update()
        # validation path from save()'s.
        repo = InMemoryKnowledgeRepository()
        repo.save(one_cko)
        repo._validate = _AlwaysFailValidator.validate  # type: ignore[attr-defined]

        with pytest.raises(CKOValidationError):
            repo.update(one_cko)


# ═══════════════════════════════════════════════════════════════════════════════
# Search / find_by_*
# ═══════════════════════════════════════════════════════════════════════════════


class TestFindBySubject:
    def test_finds_only_matching_subject(
        self, repository: KnowledgeRepository, sample_ckos: list[CanonicalKnowledgeObject]
    ) -> None:
        for cko in sample_ckos:
            repository.save(cko)

        results = repository.find_by_subject(SubjectArea.MATHEMATICS)

        assert len(results) >= 1
        assert all(c.subject.subject_area == SubjectArea.MATHEMATICS for c in results)


class TestFindByClass:
    def test_finds_only_matching_grade(
        self, repository: KnowledgeRepository, sample_ckos: list[CanonicalKnowledgeObject]
    ) -> None:
        for cko in sample_ckos:
            repository.save(cko)
        target_grade = sample_ckos[0].subject.education_level.grade_or_year

        results = repository.find_by_class(target_grade)

        assert len(results) >= 1
        assert all(c.subject.education_level.grade_or_year == target_grade for c in results)


class TestFindByTopic:
    def test_finds_only_matching_topic_code(
        self, repository: KnowledgeRepository, sample_ckos: list[CanonicalKnowledgeObject]
    ) -> None:
        for cko in sample_ckos:
            repository.save(cko)
        target_topic = sample_ckos[0].topic.code

        results = repository.find_by_topic(target_topic)

        assert len(results) == 1
        assert results[0].topic.code == target_topic

    def test_unknown_topic_code_returns_empty(self, repository: KnowledgeRepository) -> None:
        assert repository.find_by_topic("NOT-A-REAL-TOPIC") == []


class TestFindByCurriculumVersion:
    def test_no_ckos_reference_a_version_by_default(
        self, repository: KnowledgeRepository, sample_ckos: list[CanonicalKnowledgeObject]
    ) -> None:
        for cko in sample_ckos:
            repository.save(cko)

        assert repository.find_by_curriculum_version("UG-PRI-2018-r2") == []

    def test_finds_ckos_referencing_a_set_version(
        self, repository: KnowledgeRepository, one_cko: CanonicalKnowledgeObject
    ) -> None:
        versioned = one_cko.model_copy(
            update={
                "metadata": one_cko.metadata.model_copy(
                    update={"curriculum_version_id": "UG-PRI-2018-r2"}
                )
            }
        )
        repository.save(versioned)

        results = repository.find_by_curriculum_version("UG-PRI-2018-r2")
        assert [c.cko_id for c in results] == [versioned.cko_id]


class TestSearchWithMultipleFilters:
    def test_combining_filters_narrows_results(
        self, repository: KnowledgeRepository, sample_ckos: list[CanonicalKnowledgeObject]
    ) -> None:
        for cko in sample_ckos:
            repository.save(cko)
        target = sample_ckos[0]

        results = repository.search(
            SearchFilter(
                subject_area=target.subject.subject_area,
                grade_or_year=target.subject.education_level.grade_or_year,
                topic_code=target.topic.code,
            )
        )

        assert [c.cko_id for c in results] == [target.cko_id]

    def test_empty_filter_matches_everything(
        self, repository: KnowledgeRepository, sample_ckos: list[CanonicalKnowledgeObject]
    ) -> None:
        for cko in sample_ckos:
            repository.save(cko)

        results = repository.search(SearchFilter())

        assert len(results) == len(sample_ckos)

    def test_document_source_filter(
        self, repository: KnowledgeRepository, one_cko: CanonicalKnowledgeObject
    ) -> None:
        repository.save(one_cko)

        results = repository.search(SearchFilter(document_source=one_cko.metadata.source))
        assert [c.cko_id for c in results] == [one_cko.cko_id]

        no_match = repository.search(SearchFilter(document_source="not-a-real-source"))
        assert no_match == []
