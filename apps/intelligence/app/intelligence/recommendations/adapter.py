"""
StudentRecommendationProviderAdapter — the first concrete implementation
of ``app.learning.recommendations.BaseRecommendationProvider``.

That interface was deliberately left abstract-only in the Learning
Session milestone ("no concrete implementation exists anywhere in this
package... deciding what to recommend next is a pedagogical judgement
call... this mirrors app.ai.skills.base.BaseSkill" — see
``app/learning/README.md``). This engine's deterministic, multi-signal
scoring (see ``engine.py``) is exactly that judgement call, made without
any LLM — so this adapter fulfils the seam.

``BaseRecommendationProvider.recommend()`` takes only a ``SessionContext``
(subject/level/grade/topic scope) — it carries no ``student_id`` (that
lives one level up, on ``LearningSession.student_id``). This adapter is
therefore constructed per student — mirroring how a real caller already
knows which student's session it is building recommendations for — not
looked up from the context itself.
"""

from __future__ import annotations

from app.domain.learning import LearningObjective
from app.intelligence.recommendations.engine import BaseRecommendationEngine, RecommendationEngine
from app.intelligence.student_model.models import SubjectProgress
from app.intelligence.student_model.service import StudentProfileService
from app.learning.models.models import SessionContext
from app.learning.recommendations.base import BaseRecommendationProvider


class StudentRecommendationProviderAdapter(BaseRecommendationProvider):
    def __init__(
        self,
        student_id: str,
        student_profile_service: StudentProfileService,
        recommendation_engine: BaseRecommendationEngine | None = None,
    ) -> None:
        self._student_id = student_id
        self._profiles = student_profile_service
        self._engine = recommendation_engine or RecommendationEngine()

    def recommend(self, context: SessionContext, *, limit: int = 3) -> list[LearningObjective]:
        if context.subject_area is None:
            return []

        profile = self._profiles.get_or_create_profile(self._student_id)
        subject_progress = profile.progress_for(context.subject_area) or SubjectProgress(
            subject_area=context.subject_area
        )
        studied_topic_codes = set(profile.learning_history.topic_codes_studied) if profile.learning_history else set()

        recommendations = self._engine.recommend(
            subject_progress, studied_topic_codes=studied_topic_codes, limit=limit
        )

        return [
            LearningObjective(
                code=f"REC-{recommendation.topic_code}",
                description=recommendation.explanation or f"Study {recommendation.topic_code}.",
                subject_area=recommendation.subject_area,
                topic_code=recommendation.topic_code,
            )
            for recommendation in recommendations
        ]
