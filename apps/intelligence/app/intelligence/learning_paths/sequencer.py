"""LearningSequencer — dependency-respecting study order and next-topic suggestions for one subject."""

from __future__ import annotations

from app.intelligence.learning_paths.graph import BaseDependencyGraph
from app.intelligence.learning_paths.models import LearningSequence, NextTopicSuggestion
from app.intelligence.models.models import TopicReference
from app.knowledge.schemas.enums import SubjectArea

DEFAULT_SUGGESTION_LIMIT = 5


class LearningSequencer:
    """Wraps one subject's ``BaseDependencyGraph`` with sequencing and next-topic suggestion."""

    def __init__(self, graph: BaseDependencyGraph, subject_area: SubjectArea) -> None:
        self._graph = graph
        self._subject_area = subject_area

    def build_sequence(self) -> LearningSequence:
        """The full dependency-respecting study order for this subject."""
        return LearningSequence(subject_area=self._subject_area, topic_codes=self._graph.topological_order())

    def suggest_next_topics(
        self, completed_topic_codes: set[str], *, limit: int = DEFAULT_SUGGESTION_LIMIT
    ) -> list[NextTopicSuggestion]:
        """
        Topics not yet completed whose prerequisites are all satisfied, alphabetically
        ordered for determinism, up to *limit*.
        """
        candidates = sorted(
            code
            for code in self._graph.topics()
            if code not in completed_topic_codes and self._graph.is_satisfied(code, completed_topic_codes)
        )

        suggestions: list[NextTopicSuggestion] = []
        for code in candidates[:limit]:
            prereqs = self._graph.prerequisites_of(code)
            reason = (
                "No prerequisites required."
                if not prereqs
                else f"Prerequisites already completed: {', '.join(prereqs)}."
            )
            suggestions.append(
                NextTopicSuggestion(
                    topic_reference=TopicReference(subject_area=self._subject_area, topic_code=code),
                    reason=reason,
                )
            )
        return suggestions
