"""
BaseQualityGate — abstract contract for turning a ``QualityScore`` into a
pass/fail decision with human-readable reasons.

Distinct from ``app.knowledge.validators.CKOValidator`` (structural CKO
correctness — duplicate codes, unknown learning-outcome references) and
``app.knowledge.generator.validator.GenerationValidator`` (Pydantic +
``CKOValidator`` combined, applied during generation) — this gate never
inspects a CKO's structure at all. It only interprets a ``QualityScore``
against ``ApprovalThresholds``, explaining *why* a job passed or failed
quality validation for the (human) reviewer's benefit.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from pydantic import BaseModel, Field

from app.quality.scoring.models import ApprovalThresholds, QualityScore, QualityScoringInput
from app.quality.scoring.scorer import BaseQualityScorer, QualityScorer


class QualityGateResult(BaseModel):
    """The gate's verdict for one job: the score plus why it passed or failed."""

    model_config = {"frozen": True}

    score: QualityScore
    passed: bool
    reasons: list[str] = Field(default_factory=list)


class BaseQualityGate(ABC):
    """Abstract contract: evaluate ``QualityScoringInput`` into a ``QualityGateResult``."""

    @abstractmethod
    def evaluate(self, scoring_input: QualityScoringInput, thresholds: ApprovalThresholds) -> QualityGateResult:
        """Score *scoring_input* and explain whether it meets *thresholds*."""
        ...


class QualityGate(BaseQualityGate):
    """Computes a score (via an injected ``BaseQualityScorer``) and explains the pass/fail verdict."""

    def __init__(self, scorer: BaseQualityScorer | None = None) -> None:
        self._scorer = scorer or QualityScorer()

    def evaluate(self, scoring_input: QualityScoringInput, thresholds: ApprovalThresholds) -> QualityGateResult:
        score = self._scorer.score(scoring_input, thresholds)

        reasons: list[str] = []
        if score.extraction_score < thresholds.minimum_extraction_score:
            reasons.append(
                f"Extraction score {score.extraction_score:.1f} is below the minimum "
                f"{thresholds.minimum_extraction_score:.1f}."
            )
        if score.classification_score < thresholds.minimum_classification_score:
            reasons.append(
                f"Classification score {score.classification_score:.1f} is below the minimum "
                f"{thresholds.minimum_classification_score:.1f}."
            )
        if score.metadata_score < thresholds.minimum_metadata_score:
            reasons.append(
                f"Metadata score {score.metadata_score:.1f} is below the minimum "
                f"{thresholds.minimum_metadata_score:.1f}."
            )
        if score.overall_score < thresholds.minimum_overall_score:
            reasons.append(
                f"Overall score {score.overall_score:.1f} is below the minimum "
                f"{thresholds.minimum_overall_score:.1f}."
            )

        return QualityGateResult(score=score, passed=score.passed, reasons=reasons)
