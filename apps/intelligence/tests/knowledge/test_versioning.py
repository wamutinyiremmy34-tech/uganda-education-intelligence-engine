"""
Tests for curriculum versioning (app.knowledge.schemas.versioning,
app.knowledge.versioning.registry) and its backward compatibility with the
pre-existing, un-versioned CKO schema and sample fixtures.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.knowledge.objects.factory import CKORepository
from app.knowledge.schemas.metadata import CKOMetadata
from app.knowledge.schemas.versioning import (
    CurriculumAuthority,
    CurriculumVersion,
    VersionStatus,
)
from app.knowledge.validators.registry import CKOValidator
from app.knowledge.validators.rules import validate_curriculum_version_id_shape
from app.knowledge.versioning.registry import CurriculumVersionRegistry

SAMPLES_DIR = Path(__file__).parent.parent.parent / "app" / "knowledge" / "versioning" / "samples"
CKO_SAMPLES_DIR = Path(__file__).parent.parent.parent / "app" / "knowledge" / "objects" / "samples"


def _version(**overrides: object) -> CurriculumVersion:
    defaults: dict[str, object] = dict(
        version_id="UG-TEST-r1",
        curriculum_code="UG-TEST",
        authority=CurriculumAuthority.NCDC,
        effective_from=date(2020, 1, 1),
    )
    defaults.update(overrides)
    return CurriculumVersion(**defaults)  # type: ignore[arg-type]


# ═══════════════════════════════════════════════════════════════════════════════
# CurriculumVersion model
# ═══════════════════════════════════════════════════════════════════════════════


class TestCurriculumVersionConstruction:
    def test_minimal_valid_construction(self) -> None:
        version = _version()
        assert version.status == VersionStatus.ACTIVE
        assert version.version == "1.0.0"
        assert version.is_open_ended is True

    def test_is_frozen(self) -> None:
        version = _version()
        with pytest.raises(ValidationError):
            version.status = VersionStatus.ARCHIVED  # type: ignore[misc]


class TestEffectiveDateValidation:
    def test_effective_until_before_effective_from_raises(self) -> None:
        with pytest.raises(ValidationError, match="must not be before"):
            _version(effective_from=date(2020, 1, 1), effective_until=date(2019, 1, 1))

    def test_effective_until_equal_to_effective_from_is_allowed(self) -> None:
        version = _version(effective_from=date(2020, 1, 1), effective_until=date(2020, 1, 1))
        assert version.effective_until == version.effective_from

    def test_open_ended_when_effective_until_is_none(self) -> None:
        version = _version(effective_until=None)
        assert version.is_open_ended is True


class TestSupersedesValidation:
    def test_cannot_supersede_itself(self) -> None:
        with pytest.raises(ValidationError, match="cannot supersede itself"):
            _version(version_id="X", supersedes_version_id="X")

    def test_can_supersede_a_different_version(self) -> None:
        version = _version(version_id="X", supersedes_version_id="Y")
        assert version.supersedes_version_id == "Y"


class TestIsEffectiveOn:
    def test_true_within_range(self) -> None:
        version = _version(effective_from=date(2020, 1, 1), effective_until=date(2020, 12, 31))
        assert version.is_effective_on(date(2020, 6, 1)) is True

    def test_false_before_effective_from(self) -> None:
        version = _version(effective_from=date(2020, 1, 1))
        assert version.is_effective_on(date(2019, 12, 31)) is False

    def test_false_after_effective_until(self) -> None:
        version = _version(effective_from=date(2020, 1, 1), effective_until=date(2020, 12, 31))
        assert version.is_effective_on(date(2021, 1, 1)) is False

    def test_true_indefinitely_when_open_ended(self) -> None:
        version = _version(effective_from=date(2020, 1, 1), effective_until=None)
        assert version.is_effective_on(date(2099, 1, 1)) is True


# ═══════════════════════════════════════════════════════════════════════════════
# CurriculumVersionRegistry
# ═══════════════════════════════════════════════════════════════════════════════


class TestRegistryLoading:
    def test_loads_all_bundled_sample_versions(self) -> None:
        registry = CurriculumVersionRegistry.from_directory(SAMPLES_DIR)
        assert len(registry) == 3

    def test_missing_directory_starts_empty_without_raising(self, tmp_path: Path) -> None:
        registry = CurriculumVersionRegistry.from_directory(tmp_path / "does-not-exist")
        assert len(registry) == 0


class TestRegistryQueries:
    def test_get_returns_none_for_unknown_id(self) -> None:
        registry = CurriculumVersionRegistry.from_directory(SAMPLES_DIR)
        assert registry.get("does-not-exist") is None

    def test_get_or_raise_raises_key_error(self) -> None:
        registry = CurriculumVersionRegistry.from_directory(SAMPLES_DIR)
        with pytest.raises(KeyError):
            registry.get_or_raise("does-not-exist")

    def test_get_resolves_superseded_versions_too(self) -> None:
        registry = CurriculumVersionRegistry.from_directory(SAMPLES_DIR)
        superseded = registry.get_or_raise("UG-PRI-2018-r1")
        assert superseded.status == VersionStatus.SUPERSEDED

    def test_contains(self) -> None:
        registry = CurriculumVersionRegistry.from_directory(SAMPLES_DIR)
        assert "UG-PRI-2018-r2" in registry
        assert "not-a-real-id" not in registry

    def test_add_rejects_duplicate_version_id(self) -> None:
        registry = CurriculumVersionRegistry()
        registry.add(_version())
        with pytest.raises(ValueError, match="already registered"):
            registry.add(_version())


class TestHistoryOf:
    def test_walks_the_supersession_chain_newest_first(self) -> None:
        registry = CurriculumVersionRegistry.from_directory(SAMPLES_DIR)
        chain = registry.history_of("UG-PRI-2018-r2")
        assert [v.version_id for v in chain] == ["UG-PRI-2018-r2", "UG-PRI-2018-r1"]

    def test_single_entry_when_nothing_is_superseded(self) -> None:
        registry = CurriculumVersionRegistry.from_directory(SAMPLES_DIR)
        chain = registry.history_of("UG-PRI-2018-r1")
        assert [v.version_id for v in chain] == ["UG-PRI-2018-r1"]

    def test_empty_for_unknown_version(self) -> None:
        registry = CurriculumVersionRegistry.from_directory(SAMPLES_DIR)
        assert registry.history_of("does-not-exist") == []


class TestResolveEffective:
    def test_resolves_the_historical_ncdc_version(self) -> None:
        registry = CurriculumVersionRegistry.from_directory(SAMPLES_DIR)
        version = registry.resolve_effective(
            "UG-PRI-2018", as_of=date(2019, 1, 1), authority=CurriculumAuthority.NCDC
        )
        assert version is not None and version.version_id == "UG-PRI-2018-r1"

    def test_resolves_the_current_ncdc_version(self) -> None:
        registry = CurriculumVersionRegistry.from_directory(SAMPLES_DIR)
        version = registry.resolve_effective("UG-PRI-2018", authority=CurriculumAuthority.NCDC)
        assert version is not None and version.version_id == "UG-PRI-2018-r2"

    def test_ncdc_and_uneb_versions_of_the_same_curriculum_code_do_not_collide(self) -> None:
        registry = CurriculumVersionRegistry.from_directory(SAMPLES_DIR)
        ncdc = registry.resolve_effective("UG-PRI-2018", authority=CurriculumAuthority.NCDC)
        uneb = registry.resolve_effective("UG-PRI-2018", authority=CurriculumAuthority.UNEB)
        assert ncdc is not None and uneb is not None
        assert ncdc.version_id != uneb.version_id
        assert ncdc.authority == CurriculumAuthority.NCDC
        assert uneb.authority == CurriculumAuthority.UNEB

    def test_returns_none_when_nothing_matches(self) -> None:
        registry = CurriculumVersionRegistry.from_directory(SAMPLES_DIR)
        assert registry.resolve_effective("NOT-A-REAL-CURRICULUM") is None

    def test_returns_none_before_any_version_existed(self) -> None:
        registry = CurriculumVersionRegistry.from_directory(SAMPLES_DIR)
        version = registry.resolve_effective(
            "UG-PRI-2018", as_of=date(2000, 1, 1), authority=CurriculumAuthority.NCDC
        )
        assert version is None


# ═══════════════════════════════════════════════════════════════════════════════
# Backward compatibility
# ═══════════════════════════════════════════════════════════════════════════════


class TestBackwardCompatibility:
    def test_cko_metadata_defaults_curriculum_version_id_to_none(self) -> None:
        metadata = CKOMetadata()
        assert metadata.curriculum_version_id is None

    def test_validator_accepts_missing_curriculum_version_id(self) -> None:
        # Should not raise for the shape rule specifically.
        validate_curriculum_version_id_shape(CKOMetadata())

    def test_validator_rejects_blank_but_set_curriculum_version_id(self) -> None:
        # str_strip_whitespace normalises "   " to "" at construction time;
        # the rule must still reject that as "blank but set".
        metadata = CKOMetadata(curriculum_version_id="   ")
        assert metadata.curriculum_version_id == ""
        with pytest.raises(ValueError, match="must not be blank"):
            validate_curriculum_version_id_shape(metadata)

    def test_all_bundled_cko_samples_still_load_and_validate_unchanged(self) -> None:
        repo = CKORepository.from_directory(CKO_SAMPLES_DIR)
        assert len(repo) == 5
        for cko in repo.list_all():
            assert cko.metadata.curriculum_version_id is None
            assert CKOValidator.validate(cko) == []

    def test_new_cko_can_set_curriculum_version_id(self) -> None:
        repo = CKORepository.from_directory(CKO_SAMPLES_DIR)
        cko = repo.list_all()[0]
        updated = cko.model_copy(
            update={"metadata": cko.metadata.model_copy(update={"curriculum_version_id": "UG-PRI-2018-r2"})}
        )
        assert CKOValidator.validate(updated) == []
        assert updated.metadata.curriculum_version_id == "UG-PRI-2018-r2"
