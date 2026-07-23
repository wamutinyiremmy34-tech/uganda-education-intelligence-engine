"""
MasteryBand / classify_mastery — a shared, deterministic labelling of a
0-100 mastery score, used by the Student Model (flagging weak topics),
the Recommendation Engine (prioritising weak-topic review), and Analytics
(mastery-band distributions) alike. Mirrors
``app.quality.confidence.ConfidenceClassifier``'s role for quality
scores — a fixed-cutoff label, not a computed judgement.
"""

from __future__ import annotations

from enum import StrEnum

_DEVELOPING_CUTOFF = 40.0
_PROFICIENT_CUTOFF = 70.0
_MASTERED_CUTOFF = 90.0


class MasteryBand(StrEnum):
    WEAK = "weak"
    DEVELOPING = "developing"
    PROFICIENT = "proficient"
    MASTERED = "mastered"


def classify_mastery(mastery_level: float) -> MasteryBand:
    """Map a 0-100 mastery score onto a ``MasteryBand``."""
    if mastery_level >= _MASTERED_CUTOFF:
        return MasteryBand.MASTERED
    if mastery_level >= _PROFICIENT_CUTOFF:
        return MasteryBand.PROFICIENT
    if mastery_level >= _DEVELOPING_CUTOFF:
        return MasteryBand.DEVELOPING
    return MasteryBand.WEAK
