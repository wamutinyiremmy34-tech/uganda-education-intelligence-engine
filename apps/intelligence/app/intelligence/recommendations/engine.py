"""
BaseRecommendationEngine — produces prioritised ``StudyRecommendation``s
from four signals, exactly as specified:

    Student progress       — SubjectProgress.average_mastery / per-topic mastery
    Weak topics             — SubjectProgress.weak_topics
    Learning history        — studied_topic_codes (from LearningHistory)
    Curriculum progression  — next_topic_suggestions (from the Learning Path Engine)

Deliberately takes already-computed inputs rather than depending on
``KnowledgeRepository``/``StudentProfileService`` itself — composing those
collaborators is ``app.intelligence.services.IntelligenceService``'s job
(see the package README), keeping this engine a pure, easily-tested
function of its inputs.

Priority is a fixed, deterministic scoring: weak topics score highest
(the weaker the topic, the higher the priority), then curriculum
progression, then never-studied topics — no ML, no LLM.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.intelligence.learning_paths.models import NextTopicSuggestion
from app.intelligence.student_model.models import (
    RecommendationReason,
    StudyRecommendation,
    SubjectProgress,
)

DEFAULT_RECOMMENDATION_LIMIT = 5

_NEXT_IN_SEQUENCE_PRIORITY = 60.0
_UNPRACTICED_PRIORITY = 40.0


class BaseRecommendationEngine(ABC):
    """Abstract contract: produce prioritised ``StudyRecommendation``s from student signals."""

    @abstractmethod
    def recommend(
        self,
        subject_progress: SubjectProgress,
        *,
        next_topic_suggestions: list[NextTopicSuggestion] | None = None,
        studied_topic_codes: set[str] | None = None,
        curriculum_topic_codes: set[str] | None = None,
        limit: int = DEFAULT_RECOMMENDATION_LIMIT,
    ) -> list[StudyRecommendation]:
        ...


class RecommendationEngine(BaseRecommendationEngine):
    def recommend(
        self,
        subject_progress: SubjectProgress,
        *,
        next_topic_suggestions: list[NextTopicSuggestion] | None = None,
        studied_topic_codes: set[str] | None = None,
        curriculum_topic_codes: set[str] | None = None,
        limit: int = DEFAULT_RECOMMENDATION_LIMIT,
    ) -> list[StudyRecommendation]:
        next_topic_suggestions = next_topic_suggestions or []
        studied_topic_codes = studied_topic_codes or set()
        curriculum_topic_codes = curriculum_topic_codes or set()
        subject_area = subject_progress.subject_area

        candidates: dict[str, StudyRecommendation] = {}

        # 1. Weak topics — the weaker the mastery, the higher the priority.
        for mastery in subject_progress.weak_topics:
            candidates[mastery.topic_code] = StudyRecommendation(
                topic_code=mastery.topic_code,
                subject_area=subject_area,
                reason=RecommendationReason.WEAK_TOPIC,
                priority=100.0 - mastery.mastery_level,
                explanation=f"Current mastery is {mastery.mastery_level:.0f}/100.",
            )

        # 2. Curriculum progression — topics whose prerequisites are already met.
        for suggestion in next_topic_suggestions:
            code = suggestion.topic_reference.topic_code
            if code in candidates:
                continue
            candidates[code] = StudyRecommendation(
                topic_code=code,
                subject_area=subject_area,
                reason=RecommendationReason.CURRICULUM_PROGRESSION,
                priority=_NEXT_IN_SEQUENCE_PRIORITY,
                explanation=suggestion.reason,
            )

        # 3. Learning history — topics that exist in the curriculum but have never been studied.
        for code in sorted(curriculum_topic_codes - studied_topic_codes):
            if code in candidates:
                continue
            candidates[code] = StudyRecommendation(
                topic_code=code,
                subject_area=subject_area,
                reason=RecommendationReason.UNPRACTICED,
                priority=_UNPRACTICED_PRIORITY,
                explanation="This topic has not been studied yet.",
            )

        ordered = sorted(candidates.values(), key=lambda rec: rec.priority, reverse=True)
        return ordered[:limit]
