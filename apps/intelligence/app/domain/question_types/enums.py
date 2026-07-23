"""
QuestionType — an alias for ``AssessmentItemType``, not a second vocabulary.

The platform only has one real notion of "what shape does a question
take" (multiple choice, true/false, short answer, ...), already modeled as
``app.knowledge.schemas.enums.AssessmentItemType``. The task's domain
layer names this concept ``question_types`` from a platform-wide,
CKO-agnostic point of view — this module supplies that name as a plain
alias (``QuestionType = AssessmentItemType``) rather than defining a
second, inevitably-drifting enum with the same nine members.
"""

from __future__ import annotations

from app.knowledge.schemas.enums import AssessmentItemType

QuestionType = AssessmentItemType

__all__ = ["QuestionType"]
