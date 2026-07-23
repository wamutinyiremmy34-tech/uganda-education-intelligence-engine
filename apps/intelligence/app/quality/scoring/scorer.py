"""
BaseQualityScorer — abstract contract for computing a ``QualityScore``
from ``QualityScoringInput``.

Every calculation is a deterministic arithmetic function of its inputs —
no LLM calls, no ML, no pedagogical judgement. Weights are internal
constants, not exposed as "AI reasoning" of any kind.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.quality.scoring.models import (
    ApprovalThresholds,
    ClassificationSignals,
    ExtractionSignals,
    MetadataSignals,
    QualityScore,
    QualityScoringInput,
)

_EXTRACTION_WEIGHT = 0.3
_CLASSIFICATION_WEIGHT = 0.3
_METADATA_WEIGHT = 0.4

_WARNING_PENALTY_PER_WARNING = 5.0
_MAX_WARNING_PENALTY = 30.0
_GENERATION_SUCCESS_WEIGHT = 90.0
_RICHNESS_BONUS_WEIGHT = 10.0


class BaseQualityScorer(ABC):
    """Abstract contract: score ``QualityScoringInput`` against ``ApprovalThresholds``."""

    @abstractmethod
    def score(self, scoring_input: QualityScoringInput, thresholds: ApprovalThresholds) -> QualityScore:
        """Return a ``QualityScore`` for *scoring_input*."""
        ...


class QualityScorer(BaseQualityScorer):
    """Deterministic, weighted-average implementation of ``BaseQualityScorer``."""

    def score(self, scoring_input: QualityScoringInput, thresholds: ApprovalThresholds) -> QualityScore:
        extraction_score = self._score_extraction(scoring_input.extraction)
        classification_score = self._score_classification(scoring_input.classification)
        metadata_score = self._score_metadata(scoring_input.metadata)

        overall_score = (
            extraction_score * _EXTRACTION_WEIGHT
            + classification_score * _CLASSIFICATION_WEIGHT
            + metadata_score * _METADATA_WEIGHT
        )

        passed = (
            overall_score >= thresholds.minimum_overall_score
            and extraction_score >= thresholds.minimum_extraction_score
            and classification_score >= thresholds.minimum_classification_score
            and metadata_score >= thresholds.minimum_metadata_score
        )

        return QualityScore(
            extraction_score=extraction_score,
            classification_score=classification_score,
            metadata_score=metadata_score,
            overall_score=overall_score,
            passed=passed,
            details={"confidence_notes": list(scoring_input.classification.confidence_notes)},
        )

    @staticmethod
    def _score_extraction(signals: ExtractionSignals) -> float:
        if signals.total_pages == 0:
            return 0.0
        content_ratio = signals.content_pages / signals.total_pages
        warning_penalty = min(_MAX_WARNING_PENALTY, signals.extraction_warnings * _WARNING_PENALTY_PER_WARNING)
        return max(0.0, content_ratio * 100.0 - warning_penalty)

    @staticmethod
    def _score_classification(signals: ClassificationSignals) -> float:
        if signals.total_fields == 0:
            return 0.0
        return (signals.detected_fields / signals.total_fields) * 100.0

    @staticmethod
    def _score_metadata(signals: MetadataSignals) -> float:
        if signals.total_ckos_attempted == 0:
            return 0.0
        generation_ratio = signals.ckos_generated / signals.total_ckos_attempted
        richness_bonus = 0.0
        if signals.ckos_generated > 0:
            richness_ratio = (
                signals.ckos_with_learning_outcomes + signals.ckos_with_assessment_items
            ) / (2 * signals.ckos_generated)
            richness_bonus = _RICHNESS_BONUS_WEIGHT * richness_ratio
        return min(100.0, generation_ratio * _GENERATION_SUCCESS_WEIGHT + richness_bonus)
