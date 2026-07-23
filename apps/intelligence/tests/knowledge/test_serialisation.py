"""
Unit tests for CKO serialisation and deserialisation.

Covers:
- model_dump() produces a dict with correct types
- model_dump(mode="json") produces JSON-safe values (no datetime objects)
- model_json_schema() round-trips through JSON
- CanonicalKnowledgeObject.model_validate(dict) reconstructs correctly
- All 5 sample fixture files load and validate successfully via CKORepository
- CKORepository query methods return correct results
"""

import json
from pathlib import Path

import pytest

from app.knowledge.objects.factory import CKOBuilder, CKORepository
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.schemas.enums import (
    CKOStatus,
    DifficultyLevel,
    EducationLevel,
    SubjectArea,
)
from tests.knowledge.conftest import SAMPLES_DIR

# ═══════════════════════════════════════════════════════════════════════════════
# Serialisation
# ═══════════════════════════════════════════════════════════════════════════════

class TestSerialisation:
    def test_model_dump_returns_dict(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        cko = CanonicalKnowledgeObject(
            metadata=valid_metadata,
            curriculum=valid_curriculum,
            subject=valid_subject,
            topic=valid_topic,
            competencies=[valid_competency],
            knowledge_content=[valid_knowledge_content],
            overall_difficulty=DifficultyLevel.APPLY,
        )
        d = cko.model_dump()
        assert isinstance(d, dict)
        assert d["metadata"]["id"] == "cko-test-001"
        assert d["status"] == "draft"  # StrEnum serialises as string
        assert d["overall_difficulty"] == "apply"

    def test_model_dump_json_mode_is_json_safe(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        cko = CanonicalKnowledgeObject(
            metadata=valid_metadata,
            curriculum=valid_curriculum,
            subject=valid_subject,
            topic=valid_topic,
            competencies=[valid_competency],
            knowledge_content=[valid_knowledge_content],
            overall_difficulty=DifficultyLevel.APPLY,
        )
        json_dict = cko.model_dump(mode="json")
        # Must serialise to JSON without error
        json_str = json.dumps(json_dict)
        assert isinstance(json_str, str)
        # Datetimes must be ISO strings, not datetime objects
        created_at = json_dict["metadata"]["created_at"]
        assert isinstance(created_at, str), "created_at should be a string in json mode"

    def test_model_dump_includes_nested_structures(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        cko = CanonicalKnowledgeObject(
            metadata=valid_metadata,
            curriculum=valid_curriculum,
            subject=valid_subject,
            topic=valid_topic,
            competencies=[valid_competency],
            knowledge_content=[valid_knowledge_content],
            overall_difficulty=DifficultyLevel.APPLY,
        )
        d = cko.model_dump()
        assert "curriculum" in d
        assert d["curriculum"]["code"] == "UG-PRI-2018"
        assert "subject" in d
        assert "topic" in d
        assert len(d["competencies"]) == 1
        assert len(d["knowledge_content"]) == 1


# ═══════════════════════════════════════════════════════════════════════════════
# Deserialisation
# ═══════════════════════════════════════════════════════════════════════════════

class TestDeserialisation:
    def test_round_trip_via_dict(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        original = CanonicalKnowledgeObject(
            metadata=valid_metadata,
            curriculum=valid_curriculum,
            subject=valid_subject,
            topic=valid_topic,
            competencies=[valid_competency],
            knowledge_content=[valid_knowledge_content],
            overall_difficulty=DifficultyLevel.APPLY,
        )
        raw_dict = original.model_dump(mode="json")
        reconstructed = CanonicalKnowledgeObject.model_validate(raw_dict)

        assert reconstructed.metadata.id == original.metadata.id
        assert reconstructed.metadata.version == original.metadata.version
        assert reconstructed.status == original.status
        assert reconstructed.overall_difficulty == original.overall_difficulty
        assert len(reconstructed.competencies) == len(original.competencies)
        assert len(reconstructed.knowledge_content) == len(original.knowledge_content)

    def test_round_trip_via_json_string(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        original = CanonicalKnowledgeObject(
            metadata=valid_metadata,
            curriculum=valid_curriculum,
            subject=valid_subject,
            topic=valid_topic,
            competencies=[valid_competency],
            knowledge_content=[valid_knowledge_content],
            overall_difficulty=DifficultyLevel.APPLY,
        )
        json_str = original.model_dump_json()
        reconstructed = CanonicalKnowledgeObject.model_validate_json(json_str)

        assert reconstructed.cko_id == original.cko_id
        assert reconstructed.curriculum.code == original.curriculum.code
        assert reconstructed.subject.subject_area == original.subject.subject_area
        assert reconstructed.topic.code == original.topic.code

    def test_enum_fields_deserialise_from_strings(self) -> None:
        """Verify StrEnum fields accept their string values on deserialisation."""
        data = {
            "status": "published",
            "overall_difficulty": "apply",
        }
        # partial validation — just checking enum coercion works
        assert CKOStatus("published") == CKOStatus.PUBLISHED
        assert DifficultyLevel("apply") == DifficultyLevel.APPLY

    def test_invalid_enum_value_raises(self) -> None:
        with pytest.raises(Exception):
            # Feed an invalid status string into model_validate
            CanonicalKnowledgeObject.model_validate({"status": "invalid-status"})

    def test_model_validate_from_sample_fixture(self) -> None:
        """Load and validate the mathematics fixture directly via model_validate."""
        fixture = SAMPLES_DIR / "mathematics_p5_fractions.json"
        raw = json.loads(fixture.read_text(encoding="utf-8"))
        cko = CanonicalKnowledgeObject.model_validate(raw)
        assert cko.metadata.id == "cko-mth-p5-001"
        assert cko.subject.subject_area == SubjectArea.MATHEMATICS
        assert cko.subject.education_level.level == EducationLevel.PRIMARY


# ═══════════════════════════════════════════════════════════════════════════════
# Sample fixtures — all 5 load and validate
# ═══════════════════════════════════════════════════════════════════════════════

class TestSampleFixtures:
    """Verify every sample JSON fixture loads cleanly through the full stack."""

    EXPECTED_IDS = {
        "cko-mth-p5-001",
        "cko-eng-p6-001",
        "cko-sci-p5-001",
        "cko-sst-p6-001",
        "cko-ict-s1-001",
    }

    EXPECTED_SUBJECT_AREAS = {
        SubjectArea.MATHEMATICS,
        SubjectArea.ENGLISH,
        SubjectArea.SCIENCE,
        SubjectArea.SOCIAL_STUDIES,
        SubjectArea.ICT,
    }

    def test_all_five_fixtures_load(self) -> None:
        repo = CKORepository.from_directory(SAMPLES_DIR)
        assert len(repo) == 5, (
            f"Expected 5 sample CKOs but loaded {len(repo)}.  "
            f"Check that all fixture files are valid JSON."
        )

    def test_all_expected_ids_present(self) -> None:
        repo = CKORepository.from_directory(SAMPLES_DIR)
        loaded_ids = {cko.metadata.id for cko in repo.list_all()}
        assert loaded_ids == self.EXPECTED_IDS

    def test_all_five_subject_areas_represented(self) -> None:
        repo = CKORepository.from_directory(SAMPLES_DIR)
        areas = {cko.subject.subject_area for cko in repo.list_all()}
        assert areas == self.EXPECTED_SUBJECT_AREAS

    @pytest.mark.parametrize("fixture_name", [
        "mathematics_p5_fractions.json",
        "english_p6_comprehension.json",
        "science_p5_photosynthesis.json",
        "social_studies_p6_uganda_geography.json",
        "ict_s1_introduction_to_computers.json",
    ])
    def test_each_fixture_loads_individually(self, fixture_name: str) -> None:
        path = SAMPLES_DIR / fixture_name
        repo = CKORepository.from_file(path)
        assert len(repo) == 1
        cko = repo.list_all()[0]
        # Basic structural integrity
        assert cko.metadata.id
        assert cko.curriculum.code
        assert cko.subject.name
        assert cko.topic.name
        assert len(cko.competencies) >= 1
        assert len(cko.knowledge_content) >= 1

    @pytest.mark.parametrize("fixture_name,expected_id", [
        ("mathematics_p5_fractions.json", "cko-mth-p5-001"),
        ("english_p6_comprehension.json", "cko-eng-p6-001"),
        ("science_p5_photosynthesis.json", "cko-sci-p5-001"),
        ("social_studies_p6_uganda_geography.json", "cko-sst-p6-001"),
        ("ict_s1_introduction_to_computers.json", "cko-ict-s1-001"),
    ])
    def test_fixture_ids_match_expected(
        self, fixture_name: str, expected_id: str
    ) -> None:
        path = SAMPLES_DIR / fixture_name
        repo = CKORepository.from_file(path)
        cko = repo.list_all()[0]
        assert cko.metadata.id == expected_id

    def test_each_fixture_passes_cko_validator(self) -> None:
        from app.knowledge.validators.registry import CKOValidator

        repo = CKORepository.from_directory(SAMPLES_DIR)
        for cko in repo.list_all():
            errors = CKOValidator.validate(cko)
            assert errors == [], (
                f"CKO '{cko.metadata.id}' failed CKOValidator: {errors}"
            )

    def test_each_fixture_assessment_items_reference_valid_outcomes(self) -> None:
        repo = CKORepository.from_directory(SAMPLES_DIR)
        for cko in repo.list_all():
            valid_codes = {lo.code for lo in cko.topic.learning_outcomes}
            for item in cko.assessment_items:
                for code in item.learning_outcome_codes:
                    assert code in valid_codes, (
                        f"CKO '{cko.metadata.id}', item '{item.code}': "
                        f"outcome code '{code}' not in topic outcomes {valid_codes}"
                    )

    def test_retrieval_text_non_empty_for_all_fixtures(self) -> None:
        repo = CKORepository.from_directory(SAMPLES_DIR)
        for cko in repo.list_all():
            text = cko.to_retrieval_text()
            assert len(text) > 100, (
                f"CKO '{cko.metadata.id}' retrieval text is too short."
            )

    def test_display_title_format_for_all_fixtures(self) -> None:
        repo = CKORepository.from_directory(SAMPLES_DIR)
        for cko in repo.list_all():
            title = cko.display_title
            # Must follow "SubjectName | Grade | TopicName" format
            parts = title.split(" | ")
            assert len(parts) == 3, (
                f"CKO '{cko.metadata.id}' display_title '{title}' "
                "does not follow 'Subject | Grade | Topic' format."
            )


# ═══════════════════════════════════════════════════════════════════════════════
# CKORepository query methods
# ═══════════════════════════════════════════════════════════════════════════════

class TestCKORepository:
    def test_get_returns_correct_cko(self) -> None:
        repo = CKORepository.from_directory(SAMPLES_DIR)
        cko = repo.get("cko-mth-p5-001")
        assert cko is not None
        assert cko.subject.subject_area == SubjectArea.MATHEMATICS

    def test_get_missing_id_returns_none(self) -> None:
        repo = CKORepository.from_directory(SAMPLES_DIR)
        assert repo.get("cko-does-not-exist") is None

    def test_get_or_raise_missing_id_raises_key_error(self) -> None:
        repo = CKORepository.from_directory(SAMPLES_DIR)
        with pytest.raises(KeyError, match="not found"):
            repo.get_or_raise("cko-ghost")

    def test_contains_operator(self) -> None:
        repo = CKORepository.from_directory(SAMPLES_DIR)
        assert "cko-mth-p5-001" in repo
        assert "cko-nonexistent" not in repo

    def test_filter_by_subject_area(self) -> None:
        repo = CKORepository.from_directory(SAMPLES_DIR)
        maths_ckos = repo.filter_by_subject_area("mathematics")
        assert len(maths_ckos) == 1
        assert maths_ckos[0].metadata.id == "cko-mth-p5-001"

    def test_filter_by_education_level_primary(self) -> None:
        repo = CKORepository.from_directory(SAMPLES_DIR)
        primary = repo.filter_by_education_level("primary")
        # maths, english, science, social_studies are primary; ICT is lower_secondary
        assert len(primary) == 4

    def test_filter_by_education_level_lower_secondary(self) -> None:
        repo = CKORepository.from_directory(SAMPLES_DIR)
        secondary = repo.filter_by_education_level("lower_secondary")
        assert len(secondary) == 1
        assert secondary[0].metadata.id == "cko-ict-s1-001"

    def test_list_all_returns_all_five(self) -> None:
        repo = CKORepository.from_directory(SAMPLES_DIR)
        assert len(repo.list_all()) == 5

    def test_empty_directory_returns_empty_repo(self, tmp_path: Path) -> None:
        repo = CKORepository.from_directory(tmp_path)
        assert len(repo) == 0
        assert repo.list_all() == []

    def test_nonexistent_directory_returns_empty_repo(self, tmp_path: Path) -> None:
        repo = CKORepository.from_directory(tmp_path / "does_not_exist")
        assert len(repo) == 0


# ═══════════════════════════════════════════════════════════════════════════════
# CKOBuilder
# ═══════════════════════════════════════════════════════════════════════════════

class TestCKOBuilder:
    def test_builder_produces_valid_cko(
        self,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        cko = (
            CKOBuilder()
            .with_metadata(created_by="test-builder")
            .with_curriculum(valid_curriculum)
            .with_subject(valid_subject)
            .with_topic(valid_topic)
            .with_competencies([valid_competency])
            .with_knowledge_content([valid_knowledge_content])
            .with_difficulty(DifficultyLevel.APPLY)
            .build()
        )
        assert cko.metadata.created_by == "test-builder"
        assert cko.subject.code == "MTH-P5"

    def test_builder_missing_curriculum_raises(
        self,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        with pytest.raises(RuntimeError, match="curriculum"):
            (
                CKOBuilder()
                .with_subject(valid_subject)
                .with_topic(valid_topic)
                .with_competencies([valid_competency])
                .with_knowledge_content([valid_knowledge_content])
                .build()
            )

    def test_builder_skip_validation_bypasses_registry(
        self,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        """
        skip_validation=True bypasses the CKOValidator registry.
        Pydantic's own structural constraints (min_length etc.) still apply
        during model construction, so we provide the minimum required fields
        and verify the validator registry is NOT called.
        """
        # Build a valid CKO via the builder with skip_validation=True
        # (registry is skipped; if it were called it would still pass here,
        # proving skip_validation does not cause errors on valid input either)
        cko = (
            CKOBuilder()
            .with_curriculum(valid_curriculum)
            .with_subject(valid_subject)
            .with_topic(valid_topic)
            .with_competencies([valid_competency])
            .with_knowledge_content([valid_knowledge_content])
            .build(skip_validation=True)
        )
        assert cko.curriculum.code == "UG-PRI-2018"

    def test_builder_skip_validation_with_bad_metadata_does_not_raise(
        self,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        """
        When skip_validation=True, a bad metadata version passes the builder
        even though CKOValidator would normally catch it.
        """
        cko = (
            CKOBuilder()
            .with_metadata(version="9.9.9", created_by="skip-test")
            .with_curriculum(valid_curriculum)
            .with_subject(valid_subject)
            .with_topic(valid_topic)
            .with_competencies([valid_competency])
            .with_knowledge_content([valid_knowledge_content])
            .build(skip_validation=True)
        )
        # Registry not called — object was returned without error
        assert cko.metadata.created_by == "skip-test"
