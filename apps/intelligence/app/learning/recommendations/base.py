"""
BaseRecommendationProvider — abstract contract for suggesting what a
learner should work on next.

No concrete implementation exists anywhere in this package. Deciding what
to recommend next is a pedagogical judgement call — business logic this
task explicitly rules out ("do not implement business logic"). This
mirrors ``app.ai.skills.base.BaseSkill`` (no concrete skill existed until
the Tutor Skill milestone) and ``app.evaluation.scorer.base.BaseScorer``
(still no concrete implementation anywhere) — this codebase's established
pattern for "the interface exists so a future milestone has somewhere to
plug in real logic."
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.domain.learning import LearningObjective
from app.learning.models.models import SessionContext


class BaseRecommendationProvider(ABC):
    """Abstract contract: suggest the next LearningObjectives for a session's current context."""

    @abstractmethod
    def recommend(self, context: SessionContext, *, limit: int = 3) -> list[LearningObjective]:
        """
        Return up to *limit* suggested next ``LearningObjective``s for *context*.

        Not implemented anywhere in this package — this is the seam a
        future milestone (real recommendation logic) fills in.
        """
        ...
