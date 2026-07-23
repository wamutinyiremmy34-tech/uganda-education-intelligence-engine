"""
Curriculum, Subject, Topic, LearningOutcome — re-exported, not redefined.

See ``app.domain.subjects.enums`` for the re-export rationale;
``app.knowledge.schemas.curriculum`` already models the full curriculum
placement spine used throughout the platform.
"""

from __future__ import annotations

from app.knowledge.schemas.curriculum import Curriculum, LearningOutcome, Subject, Topic

__all__ = ["Curriculum", "LearningOutcome", "Subject", "Topic"]
