"""
Recommendation Engine data models.

``StudyRecommendation`` and ``RecommendationReason`` are defined in
``app.intelligence.student_model`` (the task's own directory list groups
them under "STUDENT MODEL" — they travel with a ``StudentProfile``) and
re-exported here for convenience so callers of this engine don't need to
know that detail.
"""

from __future__ import annotations

from app.intelligence.student_model.models import RecommendationReason, StudyRecommendation

__all__ = ["RecommendationReason", "StudyRecommendation"]
