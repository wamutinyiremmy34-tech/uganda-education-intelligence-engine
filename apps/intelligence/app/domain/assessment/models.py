"""
AssessmentItem — re-exported, not redefined.

See ``app.domain.subjects.enums`` for the re-export rationale;
``app.knowledge.schemas.content.AssessmentItem`` already models a single
testable question in full (item type, options, correct answer,
explanation, marks, learning outcome links).
"""

from __future__ import annotations

from app.knowledge.schemas.content import AssessmentItem

__all__ = ["AssessmentItem"]
