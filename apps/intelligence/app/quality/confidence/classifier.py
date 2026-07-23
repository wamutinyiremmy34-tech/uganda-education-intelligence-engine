"""
ConfidenceLevel / ConfidenceClassifier — labels a numeric score for human
reviewers, so a reviewer sees "Classification confidence: LOW" rather
than having to interpret a raw float. Purely a labelling convenience over
scores this package already computes — no new signal, no judgement beyond
fixed cut-offs.
"""

from __future__ import annotations

from enum import StrEnum

_HIGH_CUTOFF = 80.0
_MEDIUM_CUTOFF = 50.0


class ConfidenceLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ConfidenceClassifier:
    """Maps a 0-100 score onto a ``ConfidenceLevel``."""

    def classify(self, score: float) -> ConfidenceLevel:
        if score >= _HIGH_CUTOFF:
            return ConfidenceLevel.HIGH
        if score >= _MEDIUM_CUTOFF:
            return ConfidenceLevel.MEDIUM
        return ConfidenceLevel.LOW
