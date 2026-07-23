"""
LearningObjective — genuinely new.

Distinct from ``app.knowledge.schemas.curriculum.LearningOutcome``:
a ``LearningOutcome`` is owned by a specific curriculum ``Topic`` and only
exists where a CKO author wrote one. A ``LearningObjective`` is the
lighter-weight, platform-wide concept the Learning Session module (and any
future skill) needs to track "what is this learner working towards right
now" — it MAY be derived from a curriculum ``LearningOutcome`` (via
``source_learning_outcome_code``) or set freely (e.g. a teacher-authored
goal with no CKO backing yet). No mastery/progress scoring lives on this
model — see ``app.learning.models.ProgressSnapshot`` for that boundary.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.knowledge.schemas.enums import SubjectArea


class LearningObjective(BaseModel):
    """One thing a learner is currently working towards."""

    model_config = {"frozen": True, "str_strip_whitespace": True}

    code: str = Field(..., min_length=1, max_length=32, description="Unique identifier, e.g. 'OBJ-001'.")
    description: str = Field(..., min_length=5, max_length=1000)
    subject_area: SubjectArea | None = Field(default=None)
    topic_code: str | None = Field(default=None, description="Matches Topic.code, if this objective is curriculum-scoped.")
    source_learning_outcome_code: str | None = Field(
        default=None,
        description="Matches LearningOutcome.code, if this objective was derived from one.",
    )
