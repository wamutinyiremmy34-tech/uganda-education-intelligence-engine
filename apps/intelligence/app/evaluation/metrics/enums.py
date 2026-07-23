"""
Controlled vocabulary for evaluation metrics.
"""

from enum import StrEnum


class MetricType(StrEnum):
    """
    The evaluation dimensions the framework is designed to support.

    No concrete metric implements any of these yet — see the package
    docstring. Adding a new dimension is a single new enum member plus a
    future ``BaseMetric`` subclass; nothing else in this package needs to
    change (Open/Closed).
    """

    CURRICULUM_ALIGNMENT = "curriculum_alignment"
    LEARNING_OUTCOME_COVERAGE = "learning_outcome_coverage"
    DIFFICULTY_ALIGNMENT = "difficulty_alignment"
    COMPLETENESS = "completeness"
    GROUNDEDNESS = "groundedness"
    FACTUAL_CONSISTENCY = "factual_consistency"
