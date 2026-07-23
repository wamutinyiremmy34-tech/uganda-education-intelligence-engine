"""Tests for the quality scoring signal models and QualityScorer."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.quality.scoring.models import (
    ApprovalThresholds,
    ClassificationSignals,
    ExtractionSignals,
    MetadataSignals,
    QualityScoringInput,
)
from app.quality.scoring.scorer import QualityScorer

_DEFAULT_THRESHOLDS = ApprovalThresholds()


class TestExtractionSignals:
    def test_content_pages_above_total_is_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ExtractionSignals(total_pages=1, content_pages=2)


class TestClassificationSignals:
    def test_detected_above_total_is_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ClassificationSignals(total_fields=1, detected_fields=2)


class TestMetadataSignals:
    def test_generated_above_attempted_is_rejected(self) -> None:
        with pytest.raises(ValidationError):
            MetadataSignals(total_ckos_attempted=1, ckos_generated=2)


class TestQualityScorerExtraction:
    def test_zero_pages_scores_zero(self) -> None:
        scorer = QualityScorer()
        result = scorer.score(QualityScoringInput(extraction=ExtractionSignals()), _DEFAULT_THRESHOLDS)
        assert result.extraction_score == 0.0

    def test_all_pages_with_content_and_no_warnings_scores_100(self) -> None:
        scorer = QualityScorer()
        signals = ExtractionSignals(total_pages=10, content_pages=10, extraction_warnings=0)
        result = scorer.score(QualityScoringInput(extraction=signals), _DEFAULT_THRESHOLDS)
        assert result.extraction_score == 100.0

    def test_warnings_reduce_the_score(self) -> None:
        scorer = QualityScorer()
        signals = ExtractionSignals(total_pages=10, content_pages=10, extraction_warnings=2)
        result = scorer.score(QualityScoringInput(extraction=signals), _DEFAULT_THRESHOLDS)
        assert result.extraction_score == 90.0

    def test_warning_penalty_is_capped(self) -> None:
        scorer = QualityScorer()
        signals = ExtractionSignals(total_pages=10, content_pages=10, extraction_warnings=100)
        result = scorer.score(QualityScoringInput(extraction=signals), _DEFAULT_THRESHOLDS)
        assert result.extraction_score == 70.0


class TestQualityScorerClassification:
    def test_zero_fields_scores_zero(self) -> None:
        scorer = QualityScorer()
        result = scorer.score(QualityScoringInput(classification=ClassificationSignals()), _DEFAULT_THRESHOLDS)
        assert result.classification_score == 0.0

    def test_half_detected_scores_50(self) -> None:
        scorer = QualityScorer()
        signals = ClassificationSignals(total_fields=4, detected_fields=2)
        result = scorer.score(QualityScoringInput(classification=signals), _DEFAULT_THRESHOLDS)
        assert result.classification_score == 50.0


class TestQualityScorerMetadata:
    def test_zero_attempted_scores_zero(self) -> None:
        scorer = QualityScorer()
        result = scorer.score(QualityScoringInput(metadata=MetadataSignals()), _DEFAULT_THRESHOLDS)
        assert result.metadata_score == 0.0

    def test_full_generation_with_full_richness_scores_100(self) -> None:
        scorer = QualityScorer()
        signals = MetadataSignals(
            total_ckos_attempted=2,
            ckos_generated=2,
            ckos_with_learning_outcomes=2,
            ckos_with_assessment_items=2,
        )
        result = scorer.score(QualityScoringInput(metadata=signals), _DEFAULT_THRESHOLDS)
        assert result.metadata_score == 100.0

    def test_partial_generation_scores_less_than_full(self) -> None:
        scorer = QualityScorer()
        full = MetadataSignals(total_ckos_attempted=2, ckos_generated=2)
        partial = MetadataSignals(total_ckos_attempted=2, ckos_generated=1)

        full_score = scorer.score(QualityScoringInput(metadata=full), _DEFAULT_THRESHOLDS).metadata_score
        partial_score = scorer.score(QualityScoringInput(metadata=partial), _DEFAULT_THRESHOLDS).metadata_score

        assert partial_score < full_score


class TestQualityScorerOverall:
    def test_overall_score_is_the_weighted_average(self) -> None:
        scorer = QualityScorer()
        scoring_input = QualityScoringInput(
            extraction=ExtractionSignals(total_pages=10, content_pages=10),
            classification=ClassificationSignals(total_fields=4, detected_fields=4),
            metadata=MetadataSignals(total_ckos_attempted=2, ckos_generated=2),
        )
        result = scorer.score(scoring_input, _DEFAULT_THRESHOLDS)

        assert result.extraction_score == 100.0
        assert result.classification_score == 100.0
        assert result.overall_score == pytest.approx(100.0 * 0.3 + 100.0 * 0.3 + result.metadata_score * 0.4)

    def test_passed_is_false_when_any_dimension_is_below_its_threshold(self) -> None:
        scorer = QualityScorer()
        scoring_input = QualityScoringInput(
            extraction=ExtractionSignals(total_pages=10, content_pages=1),
            classification=ClassificationSignals(total_fields=4, detected_fields=4),
            metadata=MetadataSignals(total_ckos_attempted=2, ckos_generated=2),
        )
        result = scorer.score(scoring_input, _DEFAULT_THRESHOLDS)

        assert result.extraction_score < _DEFAULT_THRESHOLDS.minimum_extraction_score
        assert result.passed is False

    def test_configurable_thresholds_change_the_verdict(self) -> None:
        scorer = QualityScorer()
        scoring_input = QualityScoringInput(
            extraction=ExtractionSignals(total_pages=10, content_pages=1),
            classification=ClassificationSignals(total_fields=4, detected_fields=4),
            metadata=MetadataSignals(total_ckos_attempted=2, ckos_generated=2),
        )
        lenient = ApprovalThresholds(
            minimum_overall_score=0.0,
            minimum_extraction_score=0.0,
            minimum_classification_score=0.0,
            minimum_metadata_score=0.0,
        )

        result = scorer.score(scoring_input, lenient)

        assert result.passed is True
