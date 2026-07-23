"""
Competency — re-exported, not redefined.

See ``app.domain.subjects.enums`` for the re-export rationale;
``app.knowledge.schemas.curriculum.Competency`` already models the
code/description/type/Bloom's-level shape used throughout the platform.
"""

from __future__ import annotations

from app.knowledge.schemas.curriculum import Competency

__all__ = ["Competency"]
