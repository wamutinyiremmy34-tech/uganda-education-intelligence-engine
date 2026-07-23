"""Tests for the Learning Path Engine: dependency graph and sequencing."""

from __future__ import annotations

import pytest

from app.intelligence.learning_paths.graph import CycleDetectedError, TopicDependencyGraph
from app.intelligence.learning_paths.sequencer import LearningSequencer
from app.knowledge.schemas.curriculum import Topic
from app.knowledge.schemas.enums import SubjectArea


def _topic(code: str, prerequisites: list[str] | None = None) -> Topic:
    return Topic(
        code=code,
        name=f"Topic {code}",
        description="A sufficiently long topic description for validation.",
        prerequisite_topic_codes=prerequisites or [],
    )


_LINEAR_TOPICS = [_topic("T1"), _topic("T2", ["T1"]), _topic("T3", ["T2"])]
_DIAMOND_TOPICS = [_topic("T1"), _topic("T2", ["T1"]), _topic("T3", ["T1"]), _topic("T4", ["T2", "T3"])]


class TestTopicDependencyGraph:
    def test_topics_lists_every_topic_code(self) -> None:
        graph = TopicDependencyGraph(_LINEAR_TOPICS)
        assert set(graph.topics()) == {"T1", "T2", "T3"}

    def test_prerequisites_of(self) -> None:
        graph = TopicDependencyGraph(_DIAMOND_TOPICS)
        assert graph.prerequisites_of("T4") == ["T2", "T3"]

    def test_prerequisites_of_a_topic_with_none_is_empty(self) -> None:
        graph = TopicDependencyGraph(_LINEAR_TOPICS)
        assert graph.prerequisites_of("T1") == []

    def test_dependents_of(self) -> None:
        graph = TopicDependencyGraph(_DIAMOND_TOPICS)
        assert set(graph.dependents_of("T1")) == {"T2", "T3"}

    def test_is_satisfied_true_when_all_prerequisites_completed(self) -> None:
        graph = TopicDependencyGraph(_DIAMOND_TOPICS)
        assert graph.is_satisfied("T4", {"T2", "T3"}) is True

    def test_is_satisfied_false_when_a_prerequisite_is_missing(self) -> None:
        graph = TopicDependencyGraph(_DIAMOND_TOPICS)
        assert graph.is_satisfied("T4", {"T2"}) is False

    def test_topological_order_respects_prerequisites(self) -> None:
        graph = TopicDependencyGraph(_LINEAR_TOPICS)
        order = graph.topological_order()
        assert order.index("T1") < order.index("T2") < order.index("T3")

    def test_topological_order_is_deterministic(self) -> None:
        graph_a = TopicDependencyGraph(_DIAMOND_TOPICS)
        graph_b = TopicDependencyGraph(list(reversed(_DIAMOND_TOPICS)))
        assert graph_a.topological_order() == graph_b.topological_order()

    def test_cycle_raises(self) -> None:
        cyclic = [_topic("A", ["B"]), _topic("B", ["A"])]
        graph = TopicDependencyGraph(cyclic)

        with pytest.raises(CycleDetectedError) as exc_info:
            graph.topological_order()

        assert set(exc_info.value.cyclic_topic_codes) == {"A", "B"}

    def test_prerequisite_outside_the_graph_is_ignored_for_in_degree(self) -> None:
        # T1 references "EXTERNAL", which isn't part of this graph — must not block ordering.
        graph = TopicDependencyGraph([_topic("T1", ["EXTERNAL"])])
        assert graph.topological_order() == ["T1"]


class TestLearningSequencer:
    def test_build_sequence_returns_the_topological_order(self) -> None:
        graph = TopicDependencyGraph(_LINEAR_TOPICS)
        sequencer = LearningSequencer(graph, SubjectArea.MATHEMATICS)

        sequence = sequencer.build_sequence()

        assert sequence.subject_area == SubjectArea.MATHEMATICS
        assert sequence.topic_codes == ["T1", "T2", "T3"]

    def test_suggest_next_topics_from_scratch_returns_topics_with_no_prerequisites(self) -> None:
        graph = TopicDependencyGraph(_DIAMOND_TOPICS)
        sequencer = LearningSequencer(graph, SubjectArea.MATHEMATICS)

        suggestions = sequencer.suggest_next_topics(set())

        assert [s.topic_reference.topic_code for s in suggestions] == ["T1"]

    def test_suggest_next_topics_after_completing_the_root(self) -> None:
        graph = TopicDependencyGraph(_DIAMOND_TOPICS)
        sequencer = LearningSequencer(graph, SubjectArea.MATHEMATICS)

        suggestions = sequencer.suggest_next_topics({"T1"})

        assert {s.topic_reference.topic_code for s in suggestions} == {"T2", "T3"}

    def test_suggest_next_topics_excludes_already_completed_topics(self) -> None:
        graph = TopicDependencyGraph(_LINEAR_TOPICS)
        sequencer = LearningSequencer(graph, SubjectArea.MATHEMATICS)

        suggestions = sequencer.suggest_next_topics({"T1", "T2"})

        assert [s.topic_reference.topic_code for s in suggestions] == ["T3"]

    def test_suggest_next_topics_respects_the_limit(self) -> None:
        many_topics = [_topic(f"T{i}") for i in range(10)]
        graph = TopicDependencyGraph(many_topics)
        sequencer = LearningSequencer(graph, SubjectArea.MATHEMATICS)

        suggestions = sequencer.suggest_next_topics(set(), limit=3)

        assert len(suggestions) == 3

    def test_suggestion_reason_names_the_satisfied_prerequisites(self) -> None:
        graph = TopicDependencyGraph(_LINEAR_TOPICS)
        sequencer = LearningSequencer(graph, SubjectArea.MATHEMATICS)

        suggestions = sequencer.suggest_next_topics({"T1"})

        assert "T1" in suggestions[0].reason
