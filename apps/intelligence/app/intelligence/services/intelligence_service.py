"""
IntelligenceService — the Educational Intelligence Layer's facade,
composing all five engines around one injected ``KnowledgeRepository``.

This is the only class in this package that wires the Competency Engine,
Learning Path Engine, Recommendation Engine, Student Model, and Analytics
together — each engine's own service/class stays independently usable
and independently testable (see each engine's own module for that), the
same layering ``AcquisitionService`` used to compose
``AcquisitionProcessor``/queue/reports in the Knowledge Acquisition
Platform milestone.
"""

from __future__ import annotations

from app.domain.competency import Competency
from app.intelligence.analytics.knowledge_analytics import (
    CurriculumCoverageAnalyzer,
    KnowledgeRepositoryAnalytics,
)
from app.intelligence.analytics.models import (
    CurriculumCoverageMetrics,
    RepositoryMetrics,
    StudentProgressMetrics,
)
from app.intelligence.analytics.quality_analytics import QualityAnalytics
from app.intelligence.analytics.student_analytics import StudentProgressAnalyzer
from app.intelligence.competencies.alignment import CurriculumAlignmentChecker
from app.intelligence.competencies.lookup import CompetencyLookupService
from app.intelligence.competencies.mapper import BaseCompetencyMapper, CompetencyMapper
from app.intelligence.competencies.models import CompetencyMapping, CurriculumAlignmentReport
from app.intelligence.learning_paths.graph import TopicDependencyGraph
from app.intelligence.learning_paths.models import LearningSequence, NextTopicSuggestion
from app.intelligence.learning_paths.sequencer import DEFAULT_SUGGESTION_LIMIT, LearningSequencer
from app.intelligence.models.mastery import MasteryBand, classify_mastery
from app.intelligence.recommendations.engine import (
    DEFAULT_RECOMMENDATION_LIMIT,
    BaseRecommendationEngine,
    RecommendationEngine,
)
from app.intelligence.student_model.models import (
    StudentProfile,
    StudyRecommendation,
    SubjectProgress,
)
from app.intelligence.student_model.service import StudentProfileService
from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.knowledge.schemas.curriculum import Topic
from app.knowledge.schemas.enums import SubjectArea
from app.quality.reports.summary import QualitySummaryReport
from app.quality.scoring.models import QualityScore

_COMPLETED_BANDS = frozenset({MasteryBand.PROFICIENT, MasteryBand.MASTERED})


class IntelligenceService:
    def __init__(
        self,
        knowledge_repository: KnowledgeRepository,
        student_profile_service: StudentProfileService | None = None,
        competency_mapper: BaseCompetencyMapper | None = None,
        recommendation_engine: BaseRecommendationEngine | None = None,
    ) -> None:
        self._repository = knowledge_repository
        self._profiles = student_profile_service or StudentProfileService()
        self._competency_mapper = competency_mapper or CompetencyMapper(knowledge_repository)
        self._competency_lookup = CompetencyLookupService(self._competency_mapper)
        self._alignment_checker = CurriculumAlignmentChecker(knowledge_repository, self._competency_mapper)
        self._recommendation_engine = recommendation_engine or RecommendationEngine()
        self._repository_analytics = KnowledgeRepositoryAnalytics(knowledge_repository)
        self._coverage_analytics = CurriculumCoverageAnalyzer(knowledge_repository, self._alignment_checker)
        self._quality_analytics = QualityAnalytics()
        self._student_progress_analyzer = StudentProgressAnalyzer()

    # ── Competency Engine ──────────────────────────────────────────────────

    def get_competency(self, competency_code: str) -> Competency | None:
        return self._competency_lookup.get_competency(competency_code)

    def get_competency_mapping(self, competency_code: str) -> CompetencyMapping:
        return self._competency_lookup.get_mapping(competency_code)

    def check_curriculum_alignment(self, subject_area: SubjectArea) -> CurriculumAlignmentReport:
        return self._alignment_checker.check_subject(subject_area)

    # ── Learning Path Engine ───────────────────────────────────────────────

    def build_learning_sequence(self, subject_area: SubjectArea) -> LearningSequence:
        graph = self._build_topic_graph(subject_area)
        return LearningSequencer(graph, subject_area).build_sequence()

    def suggest_next_topics(
        self, subject_area: SubjectArea, completed_topic_codes: set[str], *, limit: int = DEFAULT_SUGGESTION_LIMIT
    ) -> list[NextTopicSuggestion]:
        graph = self._build_topic_graph(subject_area)
        return LearningSequencer(graph, subject_area).suggest_next_topics(completed_topic_codes, limit=limit)

    def _build_topic_graph(self, subject_area: SubjectArea) -> TopicDependencyGraph:
        topics_by_code: dict[str, Topic] = {}
        for cko in self._repository.find_by_subject(subject_area):
            topics_by_code[cko.topic.code] = cko.topic
        return TopicDependencyGraph(topics_by_code.values())

    # ── Recommendation Engine ──────────────────────────────────────────────

    def get_recommendations(
        self, student_id: str, subject_area: SubjectArea, *, limit: int = DEFAULT_RECOMMENDATION_LIMIT
    ) -> list[StudyRecommendation]:
        """
        The full cross-engine composition: student progress + weak topics
        (Student Model) + curriculum progression (Learning Path Engine,
        scoped to topics the Knowledge Repository actually has content
        for) + learning history -> prioritised recommendations
        (Recommendation Engine), persisted back onto the profile.
        """
        profile = self._profiles.get_or_create_profile(student_id)
        subject_progress = profile.progress_for(subject_area) or SubjectProgress(subject_area=subject_area)

        completed_topic_codes = {
            mastery.topic_code
            for mastery in subject_progress.topic_masteries
            if classify_mastery(mastery.mastery_level) in _COMPLETED_BANDS
        }
        next_topic_suggestions = self.suggest_next_topics(subject_area, completed_topic_codes)

        curriculum_topic_codes = {cko.topic.code for cko in self._repository.find_by_subject(subject_area)}
        studied_topic_codes = set(profile.learning_history.topic_codes_studied) if profile.learning_history else set()

        recommendations = self._recommendation_engine.recommend(
            subject_progress,
            next_topic_suggestions=next_topic_suggestions,
            studied_topic_codes=studied_topic_codes,
            curriculum_topic_codes=curriculum_topic_codes,
            limit=limit,
        )
        self._profiles.save_recommendations(student_id, recommendations)
        return recommendations

    # ── Student Model ──────────────────────────────────────────────────────

    def get_student_profile(self, student_id: str) -> StudentProfile:
        return self._profiles.get_or_create_profile(student_id)

    def record_topic_attempt(
        self, student_id: str, subject_area: SubjectArea, topic_code: str, *, correct: bool
    ) -> StudentProfile:
        return self._profiles.record_topic_attempt(student_id, subject_area, topic_code, correct=correct)

    # ── Analytics ──────────────────────────────────────────────────────────

    def repository_metrics(self) -> RepositoryMetrics:
        return self._repository_analytics.repository_metrics()

    def curriculum_coverage(self, subject_area: SubjectArea) -> CurriculumCoverageMetrics:
        return self._coverage_analytics.analyze(subject_area)

    def quality_summary(self, scores: list[QualityScore]) -> QualitySummaryReport:
        return self._quality_analytics.summarize(scores)

    def student_progress_metrics(self) -> StudentProgressMetrics:
        return self._student_progress_analyzer.analyze(self._profiles.list_profiles())
