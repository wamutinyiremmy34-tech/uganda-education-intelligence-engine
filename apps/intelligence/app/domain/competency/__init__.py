"""Domain layer: competencies."""

from __future__ import annotations

from app.domain.competency.enums import CompetencyType
from app.domain.competency.models import Competency

__all__ = ["Competency", "CompetencyType"]
