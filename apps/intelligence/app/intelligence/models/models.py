"""
Shared value objects used across two or more Educational Intelligence
Layer engines — kept here (rather than duplicated in every engine
subpackage) so the Competency Engine, Learning Path Engine,
Recommendation Engine, and Analytics all refer to "a topic" and "how
masterful is a learner" the same way.

Engine-specific models (``StudentProfile`` and friends, competency
mapping results, learning sequences, recommendation records, analytics
reports) live in their own engine's ``models.py`` — see the package
README for the full directory map.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.knowledge.schemas.enums import SubjectArea


class TopicReference(BaseModel):
    """A lightweight pointer to one topic — every engine's common way to refer to a topic without needing the full ``Topic``/CKO object."""

    model_config = {"frozen": True, "str_strip_whitespace": True}

    subject_area: SubjectArea
    topic_code: str = Field(..., min_length=1)
