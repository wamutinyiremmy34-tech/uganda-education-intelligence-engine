"""
EducationLevel — re-exported, not redefined.

See ``app.domain.subjects.enums`` for the re-export rationale;
``app.knowledge.schemas.enums.EducationLevel`` is the single source of
truth for Uganda's formal education system levels.
"""

from __future__ import annotations

from app.knowledge.schemas.enums import EducationLevel

__all__ = ["EducationLevel"]
