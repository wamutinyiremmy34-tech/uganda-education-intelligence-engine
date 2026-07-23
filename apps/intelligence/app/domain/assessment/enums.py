"""
Assessment-related enums.

``AssessmentItemType`` is re-exported from ``app.knowledge.schemas.enums``
(the canonical item-format vocabulary — see ``app.domain.subjects.enums``
for the re-export rationale).

``AssessmentFormat`` is genuinely new: no existing model captures *why* an
assessment is being taken (as opposed to *what shape* one question takes,
which ``AssessmentItemType`` already covers). Future skills — CBT,
Marking — need this distinction (e.g. a formative quiz vs. a summative
exam has different tolerances for question difficulty and feedback
style), so it is defined here as a reusable, platform-wide concept rather
than invented ad hoc inside a future skill.
"""

from __future__ import annotations

from enum import StrEnum

from app.knowledge.schemas.enums import AssessmentItemType

__all__ = ["AssessmentFormat", "AssessmentItemType"]


class AssessmentFormat(StrEnum):
    """Why an assessment is being taken, independent of individual item format."""

    DIAGNOSTIC = "diagnostic"
    FORMATIVE = "formative"
    SUMMATIVE = "summative"
    PRACTICE = "practice"
