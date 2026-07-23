"""
BaseScorer — abstract contract for combining metric results into a rubric
score.

No implementation exists yet. A concrete scorer will eventually:
  1. Run every ``BaseMetric`` referenced by the rubric's criteria against
     the ``EvaluationInput``.
  2. Combine the resulting ``MetricResult.score``s using each criterion's
     ``weight`` into one 0-100 ``RubricScore``.

That orchestration is deliberately not implemented here — see the package
docstring and the module-level "No AI logic yet" constraint.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.evaluation.models import EvaluationInput
from app.evaluation.rubrics.models import Rubric, RubricScore


class BaseScorer(ABC):
    """
    Abstract base class for rubric scorers.

    Concrete implementations MUST implement ``score``, which runs every
    metric a ``Rubric``'s criteria depend on and combines the results into a
    single ``RubricScore``.
    """

    @abstractmethod
    async def score(self, evaluation_input: EvaluationInput, rubric: Rubric) -> RubricScore:
        """
        Score *evaluation_input* against *rubric*.

        Args:
            evaluation_input: The response (and its curriculum context) to evaluate.
            rubric: The weighted criteria to combine metric results with.

        Returns:
            A ``RubricScore`` with one ``CriterionScore`` per rubric criterion.

        Raises:
            ValueError: If a metric required by *rubric* is not available to
                this scorer.
        """
        ...
