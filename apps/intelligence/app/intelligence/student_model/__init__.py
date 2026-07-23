"""Student Model: StudentProfile and everything it aggregates, plus its repository and service."""

from __future__ import annotations

from app.intelligence.student_model.models import (
    CompetencyProgress,
    LearningActivityOutcome,
    LearningHistory,
    LearningHistoryEntry,
    RecommendationReason,
    StudentProfile,
    StudyRecommendation,
    SubjectProgress,
    TopicMastery,
)
from app.intelligence.student_model.repository import (
    BaseStudentProfileRepository,
    InMemoryStudentProfileRepository,
    StudentProfileError,
    StudentProfileNotFoundError,
)
from app.intelligence.student_model.service import DEFAULT_MASTERY_ALPHA, StudentProfileService

__all__ = [
    "DEFAULT_MASTERY_ALPHA",
    "BaseStudentProfileRepository",
    "CompetencyProgress",
    "InMemoryStudentProfileRepository",
    "LearningActivityOutcome",
    "LearningHistory",
    "LearningHistoryEntry",
    "RecommendationReason",
    "StudentProfile",
    "StudentProfileError",
    "StudentProfileNotFoundError",
    "StudentProfileService",
    "StudyRecommendation",
    "SubjectProgress",
    "TopicMastery",
]
