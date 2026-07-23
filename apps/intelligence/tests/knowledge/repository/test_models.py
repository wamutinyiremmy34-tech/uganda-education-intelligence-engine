"""
Tests for app.knowledge.repository.models — CKORecord, SearchFilter, and the
shared filter_ckos() function.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.knowledge.repository.models.models import CKORecord, SearchFilter, filter_ckos, utcnow
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.schemas.enums import EducationLevel, SubjectArea


class TestUtcnow:
    def test_returns_timezone_aware_datetime(self) -> None:
        now = utcnow()
        assert now.tzinfo is not None


class TestCKORecord:
    def test_construction(self, one_cko: CanonicalKnowledgeObject) -> None:
        now = datetime.now(tz=UTC)
        record = CKORecord(cko=one_cko, stored_at=now, updated_at=now)
        assert record.storage_version == 1

    def test_is_frozen(self, one_cko: CanonicalKnowledgeObject) -> None:
        now = datetime.now(tz=UTC)
        record = CKORecord(cko=one_cko, stored_at=now, updated_at=now)
        with pytest.raises(ValidationError):
            record.storage_version = 2  # type: ignore[misc]

    def test_round_trips_through_json(self, one_cko: CanonicalKnowledgeObject) -> None:
        now = datetime.now(tz=UTC)
        record = CKORecord(cko=one_cko, stored_at=now, updated_at=now)

        restored = CKORecord.model_validate_json(record.model_dump_json())

        assert restored.cko.cko_id == record.cko.cko_id
        assert restored.storage_version == record.storage_version


class TestSearchFilter:
    def test_empty_filter_is_empty(self) -> None:
        assert SearchFilter().is_empty is True

    def test_non_empty_filter_is_not_empty(self) -> None:
        assert SearchFilter(subject_area=SubjectArea.MATHEMATICS).is_empty is False

    def test_matches_true_when_all_set_fields_match(
        self, one_cko: CanonicalKnowledgeObject
    ) -> None:
        filters = SearchFilter(
            subject_area=one_cko.subject.subject_area,
            education_level=one_cko.subject.education_level.level,
            grade_or_year=one_cko.subject.education_level.grade_or_year,
            topic_code=one_cko.topic.code,
        )
        assert filters.matches(one_cko) is True

    def test_matches_false_when_any_field_mismatches(
        self, one_cko: CanonicalKnowledgeObject
    ) -> None:
        filters = SearchFilter(topic_code="NOT-THE-REAL-TOPIC-CODE")
        assert filters.matches(one_cko) is False

    def test_empty_filter_matches_anything(self, one_cko: CanonicalKnowledgeObject) -> None:
        assert SearchFilter().matches(one_cko) is True

    def test_education_level_mismatch_excludes(self, one_cko: CanonicalKnowledgeObject) -> None:
        other_level = (
            EducationLevel.UPPER_SECONDARY
            if one_cko.subject.education_level.level != EducationLevel.UPPER_SECONDARY
            else EducationLevel.TERTIARY
        )
        assert SearchFilter(education_level=other_level).matches(one_cko) is False


class TestFilterCkos:
    def test_returns_all_when_filter_is_empty(
        self, sample_ckos: list[CanonicalKnowledgeObject]
    ) -> None:
        assert filter_ckos(sample_ckos, SearchFilter()) == sample_ckos

    def test_returns_only_matches(self, sample_ckos: list[CanonicalKnowledgeObject]) -> None:
        target = sample_ckos[0]
        result = filter_ckos(sample_ckos, SearchFilter(topic_code=target.topic.code))
        assert [c.cko_id for c in result] == [target.cko_id]

    def test_preserves_order(self, sample_ckos: list[CanonicalKnowledgeObject]) -> None:
        result = filter_ckos(sample_ckos, SearchFilter())
        assert [c.cko_id for c in result] == [c.cko_id for c in sample_ckos]
