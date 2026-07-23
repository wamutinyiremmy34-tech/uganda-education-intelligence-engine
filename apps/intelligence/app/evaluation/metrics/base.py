"""
BaseMetric — abstract contract every evaluation metric must implement.

No concrete metric exists yet. When real scoring is implemented (LLM-as-
judge, rule-based checks against CKO content, embedding similarity, ...),
each approach becomes its own ``BaseMetric`` subclass — callers never depend
on which one is in use, mirroring ``app.engine.llm.base.BaseLLM``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.evaluation.metrics.enums import MetricType
from app.evaluation.metrics.models import MetricResult
from app.evaluation.models import EvaluationInput


class BaseMetric(ABC):
    """
    Abstract base class for all evaluation metrics.

    Concrete implementations MUST implement:
      - ``metric_type`` — which ``MetricType`` this metric computes
      - ``evaluate``    — compute a ``MetricResult`` for a given input

    Implementations SHOULD be stateless / side-effect-free so they can be
    safely reused across concurrent evaluations.
    """

    @property
    @abstractmethod
    def metric_type(self) -> MetricType:
        """The ``MetricType`` this metric computes."""
        ...

    @abstractmethod
    async def evaluate(self, evaluation_input: EvaluationInput) -> MetricResult:
        """
        Compute this metric for *evaluation_input*.

        Args:
            evaluation_input: The response (and its curriculum context) to evaluate.

        Returns:
            A ``MetricResult`` whose ``metric_type`` matches ``self.metric_type``.

        Raises:
            ValueError: If *evaluation_input* lacks what this metric needs
                (e.g. no ``source_ckos`` for a groundedness check).
        """
        ...
