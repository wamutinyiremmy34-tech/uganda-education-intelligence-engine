"""
Student Model data models: ``StudentProfile`` and everything it aggregates.

    TopicMastery         — how well a learner knows one topic
    CompetencyProgress   — how well a learner has developed one competency
                            (derived from the TopicMasteries of topics that
                            contribute to it — see
                            ``app.intelligence.competencies``)
    SubjectProgress       — every TopicMastery/CompetencyProgress within one subject
    LearningHistoryEntry  — one recorded study activity
    LearningHistory       — a learner's full activity log
    StudyRecommendation   — one suggested next study action (populated by
                            ``app.intelligence.recommendations``, stored
                            here so it travels with the profile)
    StudentProfile        — the aggregate root

No mastery/progress value here is computed by an LLM or ML model — every
update is deterministic arithmetic (see ``student_model/service.py``).
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, Field

from app.intelligence.models.mastery import MasteryBand, classify_mastery
from app.knowledge.schemas.enums import SubjectArea

__all__ = [
    "CompetencyProgress",
    "LearningActivityOutcome",
    "LearningHistory",
    "LearningHistoryEntry",
    "RecommendationReason",
    "StudentProfile",
    "StudyRecommendation",
    "SubjectProgress",
    "TopicMastery",
]


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


class TopicMastery(BaseModel):
    """How well a learner currently knows one topic."""

    model_config = {"str_strip_whitespace": True}

    topic_code: str = Field(..., min_length=1)
    mastery_level: float = Field(default=0.0, ge=0.0, le=100.0)
    attempts: int = Field(default=0, ge=0)
    correct_attempts: int = Field(default=0, ge=0)
    last_practiced_at: datetime | None = Field(default=None)

    @property
    def band(self) -> MasteryBand:
        return classify_mastery(self.mastery_level)

    @property
    def is_weak(self) -> bool:
        return self.band == MasteryBand.WEAK


class CompetencyProgress(BaseModel):
    """How well a learner has developed one competency, derived from contributing topics' mastery."""

    model_config = {"str_strip_whitespace": True}

    competency_code: str = Field(..., min_length=1)
    mastery_level: float = Field(default=0.0, ge=0.0, le=100.0)
    contributing_topic_codes: list[str] = Field(default_factory=list)

    @property
    def band(self) -> MasteryBand:
        return classify_mastery(self.mastery_level)


class LearningActivityOutcome(StrEnum):
    """What happened during one recorded study activity."""

    CORRECT = "correct"
    INCORRECT = "incorrect"
    REVIEWED = "reviewed"


class LearningHistoryEntry(BaseModel):
    """One recorded study activity."""

    model_config = {"frozen": True, "str_strip_whitespace": True}

    topic_code: str = Field(..., min_length=1)
    subject_area: SubjectArea
    outcome: LearningActivityOutcome
    occurred_at: datetime = Field(default_factory=_utcnow)


class LearningHistory(BaseModel):
    """A learner's full study activity log."""

    model_config = {"str_strip_whitespace": True}

    student_id: str = Field(..., min_length=1)
    entries: list[LearningHistoryEntry] = Field(default_factory=list)

    @property
    def topic_codes_studied(self) -> list[str]:
        """Every distinct topic code appearing in this history, in first-seen order."""
        seen: list[str] = []
        for entry in self.entries:
            if entry.topic_code not in seen:
                seen.append(entry.topic_code)
        return seen

    def recent(self, limit: int) -> list[LearningHistoryEntry]:
        """The *limit* most recent entries, most recent first."""
        return list(reversed(self.entries[-limit:]))


class RecommendationReason(StrEnum):
    """Why a topic was recommended."""

    WEAK_TOPIC = "weak_topic"
    NEXT_IN_SEQUENCE = "next_in_sequence"
    PREREQUISITE_GAP = "prerequisite_gap"
    CURRICULUM_PROGRESSION = "curriculum_progression"
    UNPRACTICED = "unpracticed"


class StudyRecommendation(BaseModel):
    """One suggested next study action."""

    model_config = {"frozen": True, "str_strip_whitespace": True}

    topic_code: str = Field(..., min_length=1)
    subject_area: SubjectArea
    reason: RecommendationReason
    priority: float = Field(default=0.0, ge=0.0, le=100.0, description="Higher means more urgent/important.")
    explanation: str | None = Field(default=None, max_length=500)


class SubjectProgress(BaseModel):
    """Everything tracked for a learner within one subject."""

    model_config = {"str_strip_whitespace": True}

    subject_area: SubjectArea
    topic_masteries: list[TopicMastery] = Field(default_factory=list)
    competency_progress: list[CompetencyProgress] = Field(default_factory=list)

    @property
    def weak_topics(self) -> list[TopicMastery]:
        return [t for t in self.topic_masteries if t.is_weak]

    @property
    def average_mastery(self) -> float:
        if not self.topic_masteries:
            return 0.0
        return sum(t.mastery_level for t in self.topic_masteries) / len(self.topic_masteries)

    def mastery_for(self, topic_code: str) -> TopicMastery | None:
        return next((t for t in self.topic_masteries if t.topic_code == topic_code), None)


class StudentProfile(BaseModel):
    """The aggregate root: one learner's full tracked progress."""

    model_config = {"str_strip_whitespace": True}

    student_id: str = Field(..., min_length=1)
    subject_progress: list[SubjectProgress] = Field(default_factory=list)
    learning_history: LearningHistory | None = Field(default=None)
    current_recommendations: list[StudyRecommendation] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)

    def progress_for(self, subject_area: SubjectArea) -> SubjectProgress | None:
        return next((sp for sp in self.subject_progress if sp.subject_area == subject_area), None)
