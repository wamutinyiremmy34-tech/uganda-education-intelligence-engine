"""Tests for the domain layer's genuinely new models: AssessmentFormat, grading, LearningObjective."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.domain.assessment import AssessmentFormat
from app.domain.grading import GradeBand, GradingScale
from app.domain.learning import LearningObjective
from app.domain.subjects import SubjectArea


class TestAssessmentFormat:
    def test_has_four_members(self) -> None:
        assert set(AssessmentFormat) == {
            AssessmentFormat.DIAGNOSTIC,
            AssessmentFormat.FORMATIVE,
            AssessmentFormat.SUMMATIVE,
            AssessmentFormat.PRACTICE,
        }


class TestGradeBand:
    def test_min_above_max_is_rejected(self) -> None:
        with pytest.raises(ValidationError):
            GradeBand(label="Bad", min_score=80, max_score=50)

    def test_valid_band_constructs(self) -> None:
        band = GradeBand(label="Distinction", min_score=80, max_score=100)
        assert band.label == "Distinction"


class TestGradingScale:
    def test_requires_at_least_one_band(self) -> None:
        with pytest.raises(ValidationError):
            GradingScale(code="EMPTY", name="Empty scale", bands=[])

    def test_overlapping_bands_are_rejected(self) -> None:
        with pytest.raises(ValidationError):
            GradingScale(
                code="OVERLAP",
                name="Overlapping",
                bands=[
                    GradeBand(label="A", min_score=0, max_score=60),
                    GradeBand(label="B", min_score=50, max_score=100),
                ],
            )

    def test_non_overlapping_bands_construct(self) -> None:
        scale = GradingScale(
            code="PASS-FAIL",
            name="Pass/Fail",
            bands=[
                GradeBand(label="Fail", min_score=0, max_score=49.99),
                GradeBand(label="Pass", min_score=50, max_score=100),
            ],
        )
        assert len(scale.bands) == 2

    def test_band_for_score_finds_the_containing_band(self) -> None:
        scale = GradingScale(
            code="PASS-FAIL",
            name="Pass/Fail",
            bands=[
                GradeBand(label="Fail", min_score=0, max_score=49.99),
                GradeBand(label="Pass", min_score=50, max_score=100),
            ],
        )

        assert scale.band_for_score(75).label == "Pass"
        assert scale.band_for_score(10).label == "Fail"

    def test_band_for_score_returns_none_outside_every_band(self) -> None:
        scale = GradingScale(
            code="NARROW",
            name="Narrow",
            bands=[GradeBand(label="Only", min_score=90, max_score=100)],
        )

        assert scale.band_for_score(50) is None


class TestLearningObjective:
    def test_minimal_construction(self) -> None:
        objective = LearningObjective(code="OBJ-001", description="Understand fractions.")
        assert objective.subject_area is None
        assert objective.source_learning_outcome_code is None

    def test_can_reference_a_curriculum_learning_outcome(self) -> None:
        objective = LearningObjective(
            code="OBJ-001",
            description="Understand fractions.",
            subject_area=SubjectArea.MATHEMATICS,
            topic_code="T-003",
            source_learning_outcome_code="LO-001",
        )
        assert objective.source_learning_outcome_code == "LO-001"

    def test_is_frozen(self) -> None:
        objective = LearningObjective(code="OBJ-001", description="Understand fractions.")
        with pytest.raises(ValidationError):
            objective.description = "changed"  # type: ignore[misc]
