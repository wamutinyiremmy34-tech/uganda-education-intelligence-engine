"""
EducationLevelInfo — re-exported, not redefined.

See ``app.domain.subjects.enums`` for the re-export rationale;
``app.knowledge.schemas.curriculum.EducationLevelInfo`` already models the
level + grade/year + age range + term shape used throughout the platform.
"""

from __future__ import annotations

from app.knowledge.schemas.curriculum import EducationLevelInfo

__all__ = ["EducationLevelInfo"]
