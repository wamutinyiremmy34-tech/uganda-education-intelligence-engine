"""Tests for QualityGate and ConfidenceClassifier."""

from __future__ import annotations

from app.quality.confidence.classifier import ConfidenceClassifier, ConfidenceLevel
from app.quality.scoring.models import (
    ApprovalThresholds,
    ClassificationSignals,
    ExtractionSignals,
    MetadataSignals,
    QualityScoringInput,
)
from app.quality.validators.gate import QualityGate

_STRONG_INPUT = QualityScoringInput(
    extraction=ExtractionSignals(total_pages=10, content_pages=10),
    classification=ClassificationSignals(total_fields=4, detected_fields=4),
    metadata=MetadataSignals(total_ckos_attempted=2, ckos_generated=2, ckos_with_learning_outcomes=2, ckos_with_assessment_items=2),
)
_WEAK_INPUT = QualityScoringInput(
    extraction=ExtractionSignals(total_pages=10, content_pages=1),
    classification=ClassificationSignals(total_fields=4, detected_fields=0),
    metadata=MetadataSignals(total_ckos_attempted=2, ckos_generated=0),
)


class TestQualityGate:
    def test_strong_input_passes_with_no_reasons(self) -> None:
        result = QualityGate().evaluate(_STRONG_INPUT, ApprovalThresholds())

        assert result.passed is True
        assert result.reasons == []

    def test_weak_input_fails_with_reasons_for_every_shortfall(self) -> None:
        result = QualityGate().evaluate(_WEAK_INPUT, ApprovalThresholds())

        assert result.passed is False
        assert any("Extraction score" in r for r in result.reasons)
        assert any("Classification score" in r for r in result.reasons)
        assert any("Metadata score" in r for r in result.reasons)
        assert any("Overall score" in r for r in result.reasons)

    def test_result_carries_the_underlying_score(self) -> None:
        result = QualityGate().evaluate(_STRONG_INPUT, ApprovalThresholds())

        assert result.score.overall_score > 0


class TestConfidenceClassifier:
    def test_high_score_is_high_confidence(self) -> None:
        assert ConfidenceClassifier().classify(90.0) == ConfidenceLevel.HIGH

    def test_mid_score_is_medium_confidence(self) -> None:
        assert ConfidenceClassifier().classify(65.0) == ConfidenceLevel.MEDIUM

    def test_low_score_is_low_confidence(self) -> None:
        assert ConfidenceClassifier().classify(20.0) == ConfidenceLevel.LOW

    def test_boundary_values(self) -> None:
        assert ConfidenceClassifier().classify(80.0) == ConfidenceLevel.HIGH
        assert ConfidenceClassifier().classify(50.0) == ConfidenceLevel.MEDIUM
        assert ConfidenceClassifier().classify(49.9) == ConfidenceLevel.LOW
