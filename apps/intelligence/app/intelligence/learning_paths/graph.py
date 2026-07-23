"""
BaseDependencyGraph — abstract contract for a topic prerequisite graph.

``TopicDependencyGraph`` is built from ``app.knowledge.schemas.curriculum.
Topic``'s own ``prerequisite_topic_codes`` field — no new prerequisite
model is invented; this is a read-side graph view over data the Knowledge
layer already owns. Every algorithm here (topological sort, satisfaction
checking) is plain, deterministic graph theory — no ML, no LLM.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections import deque
from collections.abc import Iterable

from app.knowledge.schemas.curriculum import Topic


class CycleDetectedError(Exception):
    """Raised when the prerequisite graph contains a cycle, making a total order impossible."""

    def __init__(self, cyclic_topic_codes: list[str]) -> None:
        self.cyclic_topic_codes = cyclic_topic_codes
        super().__init__(
            f"Cyclic prerequisite dependency detected among topics: {', '.join(cyclic_topic_codes)}."
        )


class BaseDependencyGraph(ABC):
    """Abstract contract for a topic prerequisite graph."""

    @abstractmethod
    def topics(self) -> list[str]:
        """Every topic code in this graph."""
        ...

    @abstractmethod
    def prerequisites_of(self, topic_code: str) -> list[str]:
        """Every prerequisite topic code (within this graph) for *topic_code*."""
        ...

    @abstractmethod
    def dependents_of(self, topic_code: str) -> list[str]:
        """Every topic code that lists *topic_code* as a prerequisite."""
        ...

    @abstractmethod
    def is_satisfied(self, topic_code: str, completed_topic_codes: set[str]) -> bool:
        """True if every prerequisite of *topic_code* is present in *completed_topic_codes*."""
        ...

    @abstractmethod
    def topological_order(self) -> list[str]:
        """
        A dependency-respecting order over every topic in this graph.

        Raises:
            CycleDetectedError: If the prerequisite graph contains a cycle.
        """
        ...


class TopicDependencyGraph(BaseDependencyGraph):
    """Builds prerequisite/dependent indexes from a list of ``Topic``s within one scope (typically one subject)."""

    def __init__(self, topics: Iterable[Topic]) -> None:
        topic_list = list(topics)
        self._topic_codes = [t.code for t in topic_list]
        self._prerequisites: dict[str, list[str]] = {t.code: list(t.prerequisite_topic_codes) for t in topic_list}
        self._dependents: dict[str, list[str]] = {code: [] for code in self._topic_codes}
        for code, prereqs in self._prerequisites.items():
            for prereq in prereqs:
                if prereq in self._dependents:
                    self._dependents[prereq].append(code)

    def topics(self) -> list[str]:
        return list(self._topic_codes)

    def prerequisites_of(self, topic_code: str) -> list[str]:
        """
        Only prerequisites that are themselves part of this graph — a
        topic whose declared prerequisite belongs to a different subject
        (and so was never included when this graph was built) cannot be
        "satisfied" or ordered within this graph's own scope.
        """
        return [prereq for prereq in self._prerequisites.get(topic_code, []) if prereq in self._prerequisites]

    def dependents_of(self, topic_code: str) -> list[str]:
        return list(self._dependents.get(topic_code, []))

    def is_satisfied(self, topic_code: str, completed_topic_codes: set[str]) -> bool:
        return all(prereq in completed_topic_codes for prereq in self.prerequisites_of(topic_code))

    def topological_order(self) -> list[str]:
        """Kahn's algorithm, with alphabetical tie-breaking for a deterministic, reproducible order."""
        in_degree: dict[str, int] = {code: len(self.prerequisites_of(code)) for code in self._topic_codes}

        queue: deque[str] = deque(sorted(code for code, degree in in_degree.items() if degree == 0))
        order: list[str] = []

        while queue:
            node = queue.popleft()
            order.append(node)
            for dependent in sorted(self._dependents.get(node, [])):
                in_degree[dependent] -= 1
                if in_degree[dependent] == 0:
                    queue.append(dependent)

        if len(order) != len(self._topic_codes):
            remaining = sorted(set(self._topic_codes) - set(order))
            raise CycleDetectedError(remaining)
        return order
