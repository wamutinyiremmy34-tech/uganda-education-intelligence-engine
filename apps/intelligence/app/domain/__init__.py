"""
The domain layer — reusable domain models and enums shared across the
platform. See ``README.md`` for the full architecture and the
re-export-vs-new-model decisions made in each submodule.
"""

from __future__ import annotations

from app.domain.assessment import AssessmentFormat, AssessmentItem, AssessmentItemType
from app.domain.competency import Competency, CompetencyType
from app.domain.curriculum import Curriculum, LearningOutcome, Subject, Topic
from app.domain.education_levels import EducationLevel, EducationLevelInfo
from app.domain.grading import GradeBand, GradingScale
from app.domain.learning import LearningObjective
from app.domain.question_types import QuestionType
from app.domain.subjects import SubjectArea

__all__ = [
    "AssessmentFormat",
    "AssessmentItem",
    "AssessmentItemType",
    "Competency",
    "CompetencyType",
    "Curriculum",
    "EducationLevel",
    "EducationLevelInfo",
    "GradeBand",
    "GradingScale",
    "LearningObjective",
    "LearningOutcome",
    "QuestionType",
    "Subject",
    "SubjectArea",
    "Topic",
]
