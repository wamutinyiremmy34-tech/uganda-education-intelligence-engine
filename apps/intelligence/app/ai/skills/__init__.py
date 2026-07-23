"""
ai.skills — public re-exports.

Usage::

    from app.ai.skills import BaseSkill, SkillRegistry
"""

from app.ai.skills.base import BaseSkill
from app.ai.skills.registry import SkillRegistry

__all__ = ["BaseSkill", "SkillRegistry"]
