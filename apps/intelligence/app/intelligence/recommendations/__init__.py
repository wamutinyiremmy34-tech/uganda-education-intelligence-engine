"""Recommendation Engine: multi-signal StudyRecommendation scoring, plus the BaseRecommendationProvider adapter."""

from __future__ import annotations

from app.intelligence.recommendations.adapter import StudentRecommendationProviderAdapter
from app.intelligence.recommendations.engine import (
    DEFAULT_RECOMMENDATION_LIMIT,
    BaseRecommendationEngine,
    RecommendationEngine,
)
from app.intelligence.recommendations.models import RecommendationReason, StudyRecommendation

__all__ = [
    "DEFAULT_RECOMMENDATION_LIMIT",
    "BaseRecommendationEngine",
    "RecommendationEngine",
    "RecommendationReason",
    "StudentRecommendationProviderAdapter",
    "StudyRecommendation",
]
