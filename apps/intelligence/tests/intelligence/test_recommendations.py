"""Tests for the Recommendation Engine and the BaseRecommendationProvider adapter."""

from __future__ import annotations

from app.intelligence.learning_paths.models import NextTopicSuggestion
from app.intelligence.models.models import TopicReference
from app.intelligence.recommendations.adapter import StudentRecommendationProviderAdapter
from app.intelligence.recommendations.engine import RecommendationEngine
from app.intelligence.student_model.models import (
    RecommendationReason,
    SubjectProgress,
    TopicMastery,
)
from app.intelligence.student_model.service import StudentProfileService
from app.knowledge.schemas.enums import SubjectArea
from app.learning.models.models import SessionContext


def _next_suggestion(topic_code: str) -> NextTopicSuggestion:
    return NextTopicSuggestion(
        topic_reference=TopicReference(subject_area=SubjectArea.MATHEMATICS, topic_code=topic_code),
        reason="Prerequisites satisfied.",
    )


class TestRecommendationEngine:
    def test_weak_topics_are_recommended_with_highest_priority(self) -> None:
        subject_progress = SubjectProgress(
            subject_area=SubjectArea.MATHEMATICS,
            topic_masteries=[TopicMastery(topic_code="T1", mastery_level=10.0)],
        )

        recommendations = RecommendationEngine().recommend(subject_progress)

        assert recommendations[0].topic_code == "T1"
        assert recommendations[0].reason == RecommendationReason.WEAK_TOPIC
        assert recommendations[0].priority == 90.0

    def test_non_weak_topics_are_not_recommended_as_weak(self) -> None:
        subject_progress = SubjectProgress(
            subject_area=SubjectArea.MATHEMATICS,
            topic_masteries=[TopicMastery(topic_code="T1", mastery_level=95.0)],
        )

        recommendations = RecommendationEngine().recommend(subject_progress)

        assert recommendations == []

    def test_next_topic_suggestions_are_recommended_as_curriculum_progression(self) -> None:
        subject_progress = SubjectProgress(subject_area=SubjectArea.MATHEMATICS)

        recommendations = RecommendationEngine().recommend(
            subject_progress, next_topic_suggestions=[_next_suggestion("T2")]
        )

        assert recommendations[0].topic_code == "T2"
        assert recommendations[0].reason == RecommendationReason.CURRICULUM_PROGRESSION

    def test_unpracticed_curriculum_topics_are_recommended(self) -> None:
        subject_progress = SubjectProgress(subject_area=SubjectArea.MATHEMATICS)

        recommendations = RecommendationEngine().recommend(
            subject_progress, studied_topic_codes={"T1"}, curriculum_topic_codes={"T1", "T2"}
        )

        assert recommendations[0].topic_code == "T2"
        assert recommendations[0].reason == RecommendationReason.UNPRACTICED

    def test_weak_topic_takes_priority_over_the_same_topic_being_unpracticed_or_next(self) -> None:
        subject_progress = SubjectProgress(
            subject_area=SubjectArea.MATHEMATICS,
            topic_masteries=[TopicMastery(topic_code="T1", mastery_level=5.0)],
        )

        recommendations = RecommendationEngine().recommend(
            subject_progress,
            next_topic_suggestions=[_next_suggestion("T1")],
            curriculum_topic_codes={"T1"},
        )

        assert len(recommendations) == 1
        assert recommendations[0].reason == RecommendationReason.WEAK_TOPIC

    def test_results_are_sorted_by_priority_descending(self) -> None:
        subject_progress = SubjectProgress(
            subject_area=SubjectArea.MATHEMATICS,
            topic_masteries=[TopicMastery(topic_code="weak", mastery_level=20.0)],
        )

        recommendations = RecommendationEngine().recommend(
            subject_progress,
            next_topic_suggestions=[_next_suggestion("next")],
            studied_topic_codes=set(),
            curriculum_topic_codes={"unpracticed"},
        )

        priorities = [r.priority for r in recommendations]
        assert priorities == sorted(priorities, reverse=True)

    def test_respects_the_limit(self) -> None:
        subject_progress = SubjectProgress(
            subject_area=SubjectArea.MATHEMATICS,
            topic_masteries=[TopicMastery(topic_code=f"T{i}", mastery_level=0.0) for i in range(10)],
        )

        recommendations = RecommendationEngine().recommend(subject_progress, limit=3)

        assert len(recommendations) == 3

    def test_no_signals_yields_no_recommendations(self) -> None:
        subject_progress = SubjectProgress(subject_area=SubjectArea.MATHEMATICS)
        assert RecommendationEngine().recommend(subject_progress) == []


class TestStudentRecommendationProviderAdapter:
    def test_recommends_weak_topics_as_learning_objectives(self) -> None:
        profile_service = StudentProfileService()
        profile_service.record_topic_attempt("s1", SubjectArea.MATHEMATICS, "T1", correct=False)
        adapter = StudentRecommendationProviderAdapter("s1", profile_service)

        objectives = adapter.recommend(SessionContext(subject_area=SubjectArea.MATHEMATICS))

        assert len(objectives) == 1
        assert objectives[0].topic_code == "T1"
        assert objectives[0].subject_area == SubjectArea.MATHEMATICS

    def test_returns_empty_when_context_has_no_subject(self) -> None:
        adapter = StudentRecommendationProviderAdapter("s1", StudentProfileService())

        assert adapter.recommend(SessionContext()) == []

    def test_respects_the_limit(self) -> None:
        profile_service = StudentProfileService()
        for i in range(5):
            profile_service.record_topic_attempt("s1", SubjectArea.MATHEMATICS, f"T{i}", correct=False)
        adapter = StudentRecommendationProviderAdapter("s1", profile_service)

        objectives = adapter.recommend(SessionContext(subject_area=SubjectArea.MATHEMATICS), limit=2)

        assert len(objectives) == 2

    def test_is_a_base_recommendation_provider(self) -> None:
        from app.learning.recommendations.base import BaseRecommendationProvider

        assert issubclass(StudentRecommendationProviderAdapter, BaseRecommendationProvider)
