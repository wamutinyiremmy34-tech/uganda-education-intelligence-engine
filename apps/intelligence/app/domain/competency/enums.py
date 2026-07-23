"""
CompetencyType — re-exported, not redefined.

See ``app.domain.subjects.enums`` for the re-export rationale;
``app.knowledge.schemas.enums.CompetencyType`` is the single source of
truth for the NCDC competency categories (knowledge/skill/attitude/value).
"""

from __future__ import annotations

from app.knowledge.schemas.enums import CompetencyType

__all__ = ["CompetencyType"]
