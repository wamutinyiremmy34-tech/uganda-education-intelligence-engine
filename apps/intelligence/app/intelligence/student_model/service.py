"""
StudentProfileService — creates/retrieves StudentProfiles and records
study activity against them.

Mastery updates use a simple, deterministic exponential moving average:
``new_level = old_level + (target - old_level) * alpha``, where
``target`` is 100 for a correct attempt and 0 for an incorrect one. This
is fixed-formula arithmetic, not a trained/statistical model — the same
kind of deterministic update ``app.quality.scoring.QualityScorer`` and
``app.ai.skills.tutor.services.evaluator.TutorResponseEvaluator`` already
use elsewhere in this codebase.
"""

from __future__ import annotations

from datetime import UTC, datetime

from app.intelligence.student_model.models import (
    LearningActivityOutcome,
    LearningHistory,
    LearningHistoryEntry,
    StudentProfile,
    StudyRecommendation,
    SubjectProgress,
    TopicMastery,
)
from app.intelligence.student_model.repository import (
    BaseStudentProfileRepository,
    InMemoryStudentProfileRepository,
)
from app.knowledge.schemas.enums import SubjectArea

DEFAULT_MASTERY_ALPHA = 0.3


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


class StudentProfileService:
    def __init__(
        self,
        repository: BaseStudentProfileRepository | None = None,
        mastery_alpha: float = DEFAULT_MASTERY_ALPHA,
    ) -> None:
        self._repository = repository or InMemoryStudentProfileRepository()
        self._alpha = mastery_alpha

    def get_or_create_profile(self, student_id: str) -> StudentProfile:
        existing = self._repository.get_by_student_id(student_id)
        if existing is not None:
            return existing
        profile = StudentProfile(student_id=student_id, learning_history=LearningHistory(student_id=student_id))
        return self._repository.save(profile)

    def record_topic_attempt(
        self, student_id: str, subject_area: SubjectArea, topic_code: str, *, correct: bool
    ) -> StudentProfile:
        """Record one assessed attempt at *topic_code*, updating its mastery level and history."""
        profile = self.get_or_create_profile(student_id)
        subject_progress = profile.progress_for(subject_area) or SubjectProgress(subject_area=subject_area)
        mastery = subject_progress.mastery_for(topic_code) or TopicMastery(topic_code=topic_code)

        target = 100.0 if correct else 0.0
        updated_mastery = mastery.model_copy(
            update={
                "mastery_level": mastery.mastery_level + (target - mastery.mastery_level) * self._alpha,
                "attempts": mastery.attempts + 1,
                "correct_attempts": mastery.correct_attempts + (1 if correct else 0),
                "last_practiced_at": _utcnow(),
            }
        )
        updated_subject_progress = self._with_mastery(subject_progress, updated_mastery)
        profile = self._with_subject_progress(profile, updated_subject_progress)

        outcome = LearningActivityOutcome.CORRECT if correct else LearningActivityOutcome.INCORRECT
        profile = self._append_history(profile, topic_code, subject_area, outcome)

        return self._repository.save(profile.model_copy(update={"updated_at": _utcnow()}))

    def record_review(self, student_id: str, subject_area: SubjectArea, topic_code: str) -> StudentProfile:
        """Record that a topic was reviewed without an assessed answer — history only, mastery unchanged."""
        profile = self.get_or_create_profile(student_id)
        profile = self._append_history(profile, topic_code, subject_area, LearningActivityOutcome.REVIEWED)
        return self._repository.save(profile.model_copy(update={"updated_at": _utcnow()}))

    def get_weak_topics(self, student_id: str, subject_area: SubjectArea | None = None) -> list[TopicMastery]:
        """Every ``TopicMastery`` currently classified as weak, optionally scoped to one subject."""
        profile = self._repository.get_by_student_id(student_id)
        if profile is None:
            return []
        subjects = (
            profile.subject_progress
            if subject_area is None
            else [sp for sp in profile.subject_progress if sp.subject_area == subject_area]
        )
        return [topic for sp in subjects for topic in sp.weak_topics]

    def list_profiles(self) -> list[StudentProfile]:
        return self._repository.list_all()

    def save_recommendations(self, student_id: str, recommendations: list[StudyRecommendation]) -> StudentProfile:
        """Attach freshly computed ``StudyRecommendation``s to a profile."""
        profile = self.get_or_create_profile(student_id)
        updated = profile.model_copy(update={"current_recommendations": recommendations, "updated_at": _utcnow()})
        return self._repository.save(updated)

    # ── Internal helpers ───────────────────────────────────────────────────

    @staticmethod
    def _with_mastery(subject_progress: SubjectProgress, mastery: TopicMastery) -> SubjectProgress:
        others = [t for t in subject_progress.topic_masteries if t.topic_code != mastery.topic_code]
        return subject_progress.model_copy(update={"topic_masteries": [*others, mastery]})

    @staticmethod
    def _with_subject_progress(profile: StudentProfile, subject_progress: SubjectProgress) -> StudentProfile:
        others = [sp for sp in profile.subject_progress if sp.subject_area != subject_progress.subject_area]
        return profile.model_copy(update={"subject_progress": [*others, subject_progress]})

    @staticmethod
    def _append_history(
        profile: StudentProfile, topic_code: str, subject_area: SubjectArea, outcome: LearningActivityOutcome
    ) -> StudentProfile:
        history = profile.learning_history or LearningHistory(student_id=profile.student_id)
        entry = LearningHistoryEntry(topic_code=topic_code, subject_area=subject_area, outcome=outcome)
        updated_history = history.model_copy(update={"entries": [*history.entries, entry]})
        return profile.model_copy(update={"learning_history": updated_history})
