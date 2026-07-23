"""Tests for Knowledge Analytics: repository, curriculum coverage, quality, student progress."""

from __future__ import annotations

from app.intelligence.analytics.knowledge_analytics import (
    CurriculumCoverageAnalyzer,
    KnowledgeRepositoryAnalytics,
)
from app.intelligence.analytics.quality_analytics import QualityAnalytics
from app.intelligence.analytics.student_analytics import StudentProgressAnalyzer
from app.intelligence.models.mastery import MasteryBand
from app.intelligence.student_model.models import StudentProfile, SubjectProgress, TopicMastery
from app.knowledge.repository.memory.repository import InMemoryKnowledgeRepository
from app.knowledge.schemas.enums import CKOStatus, EducationLevel, SubjectArea
from app.quality.scoring.models import QualityScore


class TestKnowledgeRepositoryAnalytics:
    def test_total_ckos_matches_the_sample_count(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        metrics = KnowledgeRepositoryAnalytics(knowledge_repository).repository_metrics()
        assert metrics.total_ckos == 5

    def test_counts_by_subject(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        metrics = KnowledgeRepositoryAnalytics(knowledge_repository).repository_metrics()
        assert metrics.ckos_by_subject[SubjectArea.MATHEMATICS] == 1

    def test_counts_by_status(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        metrics = KnowledgeRepositoryAnalytics(knowledge_repository).repository_metrics()
        assert metrics.ckos_by_status[CKOStatus.PUBLISHED] == 5

    def test_counts_by_education_level(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        metrics = KnowledgeRepositoryAnalytics(knowledge_repository).repository_metrics()
        assert metrics.ckos_by_education_level[EducationLevel.PRIMARY] == 4
        assert metrics.ckos_by_education_level[EducationLevel.LOWER_SECONDARY] == 1

    def test_empty_repository_yields_zeroed_metrics(self) -> None:
        metrics = KnowledgeRepositoryAnalytics(InMemoryKnowledgeRepository()).repository_metrics()
        assert metrics.total_ckos == 0
        assert metrics.ckos_by_subject == {}


class TestCurriculumCoverageAnalyzer:
    def test_analyze_returns_a_coverage_ratio(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        metrics = CurriculumCoverageAnalyzer(knowledge_repository).analyze(SubjectArea.MATHEMATICS)
        assert metrics.subject_area == SubjectArea.MATHEMATICS
        assert metrics.coverage_ratio == 1.0

    def test_subject_with_no_content_has_zero_coverage(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        metrics = CurriculumCoverageAnalyzer(knowledge_repository).analyze(SubjectArea.CHEMISTRY)
        assert metrics.coverage_ratio == 0.0


class TestQualityAnalytics:
    def test_summarize_delegates_to_the_quality_report_builder(self) -> None:
        scores = [
            QualityScore(extraction_score=90, classification_score=80, metadata_score=95, overall_score=88, passed=True)
        ]

        summary = QualityAnalytics().summarize(scores)

        assert summary.total == 1
        assert summary.average_overall_score == 88.0

    def test_summarize_of_empty_list(self) -> None:
        summary = QualityAnalytics().summarize([])
        assert summary.total == 0


class TestStudentProgressAnalyzer:
    def test_empty_profile_list_returns_zeroed_metrics(self) -> None:
        metrics = StudentProgressAnalyzer().analyze([])
        assert metrics.total_students == 0

    def test_profiles_with_no_topic_masteries_yield_zeroed_averages(self) -> None:
        metrics = StudentProgressAnalyzer().analyze([StudentProfile(student_id="s1")])
        assert metrics.total_students == 1
        assert metrics.average_mastery_overall == 0.0

    def test_aggregates_mastery_across_profiles_and_subjects(self) -> None:
        profile_a = StudentProfile(
            student_id="s1",
            subject_progress=[
                SubjectProgress(
                    subject_area=SubjectArea.MATHEMATICS,
                    topic_masteries=[TopicMastery(topic_code="T1", mastery_level=20.0)],
                )
            ],
        )
        profile_b = StudentProfile(
            student_id="s2",
            subject_progress=[
                SubjectProgress(
                    subject_area=SubjectArea.ENGLISH,
                    topic_masteries=[TopicMastery(topic_code="T2", mastery_level=80.0)],
                )
            ],
        )

        metrics = StudentProgressAnalyzer().analyze([profile_a, profile_b])

        assert metrics.total_students == 2
        assert metrics.average_mastery_overall == 50.0
        assert metrics.weak_topic_count == 1
        assert metrics.mastery_band_distribution[MasteryBand.WEAK] == 1
        assert metrics.mastery_band_distribution[MasteryBand.PROFICIENT] == 1
