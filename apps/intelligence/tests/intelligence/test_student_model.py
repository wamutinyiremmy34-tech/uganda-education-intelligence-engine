"""Tests for the Student Model: models, repository, and StudentProfileService updates."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.intelligence.models.mastery import MasteryBand
from app.intelligence.student_model.models import (
    LearningActivityOutcome,
    StudentProfile,
    SubjectProgress,
    TopicMastery,
)
from app.intelligence.student_model.repository import InMemoryStudentProfileRepository
from app.intelligence.student_model.service import StudentProfileService
from app.knowledge.schemas.enums import SubjectArea


class TestTopicMastery:
    def test_band_and_is_weak(self) -> None:
        assert TopicMastery(topic_code="T1", mastery_level=10.0).band == MasteryBand.WEAK
        assert TopicMastery(topic_code="T1", mastery_level=10.0).is_weak is True
        assert TopicMastery(topic_code="T1", mastery_level=95.0).is_weak is False

    def test_mastery_level_bounds(self) -> None:
        with pytest.raises(ValidationError):
            TopicMastery(topic_code="T1", mastery_level=101.0)


class TestSubjectProgress:
    def test_weak_topics_filters_correctly(self) -> None:
        progress = SubjectProgress(
            subject_area=SubjectArea.MATHEMATICS,
            topic_masteries=[
                TopicMastery(topic_code="T1", mastery_level=10.0),
                TopicMastery(topic_code="T2", mastery_level=90.0),
            ],
        )
        assert [t.topic_code for t in progress.weak_topics] == ["T1"]

    def test_average_mastery(self) -> None:
        progress = SubjectProgress(
            subject_area=SubjectArea.MATHEMATICS,
            topic_masteries=[
                TopicMastery(topic_code="T1", mastery_level=40.0),
                TopicMastery(topic_code="T2", mastery_level=60.0),
            ],
        )
        assert progress.average_mastery == 50.0

    def test_average_mastery_of_no_topics_is_zero(self) -> None:
        assert SubjectProgress(subject_area=SubjectArea.MATHEMATICS).average_mastery == 0.0

    def test_mastery_for_returns_none_when_absent(self) -> None:
        progress = SubjectProgress(subject_area=SubjectArea.MATHEMATICS)
        assert progress.mastery_for("nope") is None


class TestStudentProfileService:
    def test_get_or_create_creates_a_fresh_profile(self) -> None:
        service = StudentProfileService()

        profile = service.get_or_create_profile("s1")

        assert profile.student_id == "s1"
        assert profile.subject_progress == []

    def test_get_or_create_returns_the_same_profile_on_second_call(self) -> None:
        service = StudentProfileService()
        first = service.get_or_create_profile("s1")

        second = service.get_or_create_profile("s1")

        assert first == second

    def test_record_topic_attempt_creates_mastery_moving_toward_the_target(self) -> None:
        service = StudentProfileService(mastery_alpha=0.5)

        profile = service.record_topic_attempt("s1", SubjectArea.MATHEMATICS, "T1", correct=True)

        mastery = profile.progress_for(SubjectArea.MATHEMATICS).mastery_for("T1")  # type: ignore[union-attr]
        assert mastery is not None
        assert mastery.mastery_level == 50.0  # 0 + (100 - 0) * 0.5
        assert mastery.attempts == 1
        assert mastery.correct_attempts == 1

    def test_repeated_correct_attempts_increase_mastery_toward_100(self) -> None:
        service = StudentProfileService(mastery_alpha=0.5)

        for _ in range(5):
            profile = service.record_topic_attempt("s1", SubjectArea.MATHEMATICS, "T1", correct=True)

        mastery = profile.progress_for(SubjectArea.MATHEMATICS).mastery_for("T1")  # type: ignore[union-attr]
        assert mastery.mastery_level > 90.0  # type: ignore[union-attr]

    def test_incorrect_attempt_decreases_mastery(self) -> None:
        service = StudentProfileService(mastery_alpha=0.5)
        service.record_topic_attempt("s1", SubjectArea.MATHEMATICS, "T1", correct=True)

        profile = service.record_topic_attempt("s1", SubjectArea.MATHEMATICS, "T1", correct=False)

        mastery = profile.progress_for(SubjectArea.MATHEMATICS).mastery_for("T1")  # type: ignore[union-attr]
        assert mastery.mastery_level == 25.0  # 50 + (0 - 50) * 0.5

    def test_attempt_appends_a_learning_history_entry(self) -> None:
        service = StudentProfileService()

        profile = service.record_topic_attempt("s1", SubjectArea.MATHEMATICS, "T1", correct=True)

        assert profile.learning_history is not None
        assert len(profile.learning_history.entries) == 1
        assert profile.learning_history.entries[0].outcome == LearningActivityOutcome.CORRECT

    def test_record_review_does_not_change_mastery(self) -> None:
        service = StudentProfileService()
        service.record_topic_attempt("s1", SubjectArea.MATHEMATICS, "T1", correct=True)

        profile = service.record_review("s1", SubjectArea.MATHEMATICS, "T1")

        mastery = profile.progress_for(SubjectArea.MATHEMATICS).mastery_for("T1")  # type: ignore[union-attr]
        assert mastery.mastery_level == pytest.approx(30.0)  # type: ignore[union-attr]
        assert profile.learning_history.entries[-1].outcome == LearningActivityOutcome.REVIEWED  # type: ignore[union-attr]

    def test_get_weak_topics_across_subjects(self) -> None:
        service = StudentProfileService()
        service.record_topic_attempt("s1", SubjectArea.MATHEMATICS, "T1", correct=False)
        service.record_topic_attempt("s1", SubjectArea.ENGLISH, "T2", correct=True)
        for _ in range(5):
            service.record_topic_attempt("s1", SubjectArea.ENGLISH, "T2", correct=True)

        weak = service.get_weak_topics("s1")

        assert [t.topic_code for t in weak] == ["T1"]

    def test_get_weak_topics_scoped_to_one_subject(self) -> None:
        service = StudentProfileService()
        service.record_topic_attempt("s1", SubjectArea.MATHEMATICS, "T1", correct=False)
        service.record_topic_attempt("s1", SubjectArea.ENGLISH, "T2", correct=False)

        weak = service.get_weak_topics("s1", subject_area=SubjectArea.ENGLISH)

        assert [t.topic_code for t in weak] == ["T2"]

    def test_get_weak_topics_of_unknown_student_is_empty(self) -> None:
        assert StudentProfileService().get_weak_topics("nope") == []

    def test_save_recommendations_persists_them_on_the_profile(self) -> None:
        from app.intelligence.student_model.models import RecommendationReason, StudyRecommendation

        service = StudentProfileService()
        rec = StudyRecommendation(
            topic_code="T1", subject_area=SubjectArea.MATHEMATICS, reason=RecommendationReason.WEAK_TOPIC, priority=90.0
        )

        profile = service.save_recommendations("s1", [rec])

        assert profile.current_recommendations == [rec]

    def test_list_profiles_returns_every_created_profile(self) -> None:
        service = StudentProfileService()
        service.get_or_create_profile("s1")
        service.get_or_create_profile("s2")

        assert {p.student_id for p in service.list_profiles()} == {"s1", "s2"}


class TestLearningHistory:
    def test_topic_codes_studied_preserves_first_seen_order_without_duplicates(self) -> None:
        service = StudentProfileService()
        service.record_topic_attempt("s1", SubjectArea.MATHEMATICS, "T1", correct=True)
        service.record_topic_attempt("s1", SubjectArea.MATHEMATICS, "T2", correct=True)
        profile = service.record_topic_attempt("s1", SubjectArea.MATHEMATICS, "T1", correct=False)

        assert profile.learning_history.topic_codes_studied == ["T1", "T2"]  # type: ignore[union-attr]

    def test_recent_returns_most_recent_first(self) -> None:
        service = StudentProfileService()
        for code in ["T1", "T2", "T3"]:
            profile = service.record_topic_attempt("s1", SubjectArea.MATHEMATICS, code, correct=True)

        recent = profile.learning_history.recent(2)  # type: ignore[union-attr]
        assert [e.topic_code for e in recent] == ["T3", "T2"]


class TestInMemoryStudentProfileRepository:
    def test_get_by_student_id_of_unknown_returns_none(self) -> None:
        assert InMemoryStudentProfileRepository().get_by_student_id("nope") is None

    def test_save_then_get(self) -> None:
        repo = InMemoryStudentProfileRepository()
        profile = StudentProfile(student_id="s1")

        repo.save(profile)

        assert repo.get_by_student_id("s1") == profile

    def test_list_all(self) -> None:
        repo = InMemoryStudentProfileRepository()
        repo.save(StudentProfile(student_id="s1"))
        repo.save(StudentProfile(student_id="s2"))

        assert {p.student_id for p in repo.list_all()} == {"s1", "s2"}
