"""Integration tests for IntelligenceService — the facade composing all five engines."""

from __future__ import annotations

from app.intelligence.services.intelligence_service import IntelligenceService
from app.intelligence.student_model.models import RecommendationReason
from app.knowledge.repository.memory.repository import InMemoryKnowledgeRepository
from app.knowledge.schemas.enums import SubjectArea


class TestCompetencyPassthroughs:
    def test_get_competency(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        service = IntelligenceService(knowledge_repository)
        competency = service.get_competency("MTH-P5-C1")
        assert competency is not None

    def test_check_curriculum_alignment(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        service = IntelligenceService(knowledge_repository)
        report = service.check_curriculum_alignment(SubjectArea.MATHEMATICS)
        assert report.coverage_ratio == 1.0


class TestLearningPathPassthroughs:
    def test_build_learning_sequence(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        service = IntelligenceService(knowledge_repository)
        sequence = service.build_learning_sequence(SubjectArea.MATHEMATICS)
        assert sequence.topic_codes == ["T-003"]

    def test_suggest_next_topics(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        service = IntelligenceService(knowledge_repository)
        suggestions = service.suggest_next_topics(SubjectArea.MATHEMATICS, set())
        assert [s.topic_reference.topic_code for s in suggestions] == ["T-003"]


class TestRecommendationComposition:
    def test_get_recommendations_flags_a_weak_topic(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        service = IntelligenceService(knowledge_repository)
        service.record_topic_attempt("s1", SubjectArea.MATHEMATICS, "T-003", correct=False)

        recommendations = service.get_recommendations("s1", SubjectArea.MATHEMATICS)

        assert recommendations[0].topic_code == "T-003"
        assert recommendations[0].reason == RecommendationReason.WEAK_TOPIC

    def test_get_recommendations_persists_them_on_the_profile(
        self, knowledge_repository: InMemoryKnowledgeRepository
    ) -> None:
        service = IntelligenceService(knowledge_repository)
        service.record_topic_attempt("s1", SubjectArea.MATHEMATICS, "T-003", correct=False)

        service.get_recommendations("s1", SubjectArea.MATHEMATICS)

        profile = service.get_student_profile("s1")
        assert len(profile.current_recommendations) >= 1

    def test_recommendations_for_a_student_with_no_history_still_returns_curriculum_topics(
        self, knowledge_repository: InMemoryKnowledgeRepository
    ) -> None:
        # With no attempts recorded, T-003 (mathematics' one sample topic, with no
        # in-subject prerequisites) is immediately available, so it surfaces via
        # curriculum progression rather than as an explicit "never studied" gap.
        service = IntelligenceService(knowledge_repository)

        recommendations = service.get_recommendations("new-student", SubjectArea.MATHEMATICS)

        assert len(recommendations) >= 1
        assert recommendations[0].topic_code == "T-003"
        assert recommendations[0].reason == RecommendationReason.CURRICULUM_PROGRESSION


class TestStudentModelPassthroughs:
    def test_record_topic_attempt_updates_mastery(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        service = IntelligenceService(knowledge_repository)

        profile = service.record_topic_attempt("s1", SubjectArea.MATHEMATICS, "T-003", correct=True)

        mastery = profile.progress_for(SubjectArea.MATHEMATICS).mastery_for("T-003")  # type: ignore[union-attr]
        assert mastery.mastery_level > 0  # type: ignore[union-attr]

    def test_get_student_profile_creates_one_if_absent(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        service = IntelligenceService(knowledge_repository)
        profile = service.get_student_profile("brand-new")
        assert profile.student_id == "brand-new"


class TestAnalyticsPassthroughs:
    def test_repository_metrics(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        service = IntelligenceService(knowledge_repository)
        assert service.repository_metrics().total_ckos == 5

    def test_curriculum_coverage(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        service = IntelligenceService(knowledge_repository)
        assert service.curriculum_coverage(SubjectArea.MATHEMATICS).coverage_ratio == 1.0

    def test_student_progress_metrics_reflects_recorded_attempts(
        self, knowledge_repository: InMemoryKnowledgeRepository
    ) -> None:
        service = IntelligenceService(knowledge_repository)
        service.record_topic_attempt("s1", SubjectArea.MATHEMATICS, "T-003", correct=True)

        metrics = service.student_progress_metrics()

        assert metrics.total_students == 1

    def test_quality_summary_delegates_to_quality_analytics(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        from app.quality.scoring.models import QualityScore

        service = IntelligenceService(knowledge_repository)
        scores = [
            QualityScore(extraction_score=100, classification_score=100, metadata_score=100, overall_score=100, passed=True)
        ]

        summary = service.quality_summary(scores)

        assert summary.total == 1
