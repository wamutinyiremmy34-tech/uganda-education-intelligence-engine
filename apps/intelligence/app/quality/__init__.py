"""
Quality assurance for generated Knowledge Objects — scoring, gating,
confidence labelling, human review, and reporting. See ``README.md`` for
the full architecture.

No LLM calls, no ML, no tutoring logic — every score is a deterministic
function of already-known signals.
"""

from __future__ import annotations

from app.quality.confidence.classifier import ConfidenceClassifier, ConfidenceLevel
from app.quality.reports.summary import QualityReportBuilder, QualitySummaryReport
from app.quality.review.models import ReviewDecision, ReviewRecord
from app.quality.review.repository import BaseReviewRepository, InMemoryReviewRepository
from app.quality.review.service import ReviewService
from app.quality.scoring.models import (
    ApprovalThresholds,
    ClassificationSignals,
    ExtractionSignals,
    MetadataSignals,
    QualityScore,
    QualityScoringInput,
)
from app.quality.scoring.scorer import BaseQualityScorer, QualityScorer
from app.quality.validators.gate import BaseQualityGate, QualityGate, QualityGateResult

__all__ = [
    "ApprovalThresholds",
    "BaseQualityGate",
    "BaseQualityScorer",
    "BaseReviewRepository",
    "ClassificationSignals",
    "ConfidenceClassifier",
    "ConfidenceLevel",
    "ExtractionSignals",
    "InMemoryReviewRepository",
    "MetadataSignals",
    "QualityGate",
    "QualityGateResult",
    "QualityReportBuilder",
    "QualityScore",
    "QualityScorer",
    "QualityScoringInput",
    "QualitySummaryReport",
    "ReviewDecision",
    "ReviewRecord",
    "ReviewService",
]
