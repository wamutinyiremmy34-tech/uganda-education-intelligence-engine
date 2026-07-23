"""Domain layer: education levels."""

from __future__ import annotations

from app.domain.education_levels.enums import EducationLevel
from app.domain.education_levels.models import EducationLevelInfo

__all__ = ["EducationLevel", "EducationLevelInfo"]
