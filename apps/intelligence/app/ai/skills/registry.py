"""
SkillRegistry — deterministic Intent -> skill name mapping.

No concrete ``BaseSkill`` exists yet, so this registry maps each ``Intent``
to the *name* every future skill implementation must register itself
under — not to a live instance. This is what lets ``AIOrchestrator``
determine "which skill is required" for a request today, without any skill
actually existing to run.
"""

from __future__ import annotations

from app.ai.routing.enums import Intent

_INTENT_SKILL_NAMES: dict[Intent, str] = {
    Intent.TUTOR: "tutor_skill",
    Intent.CBT: "cbt_skill",
    Intent.REVISION: "revision_skill",
    Intent.LESSON_PLANNING: "lesson_planning_skill",
    Intent.QUESTION_ANSWERING: "question_answering_skill",
    Intent.CONTENT_SUMMARIZATION: "content_summarization_skill",
    Intent.MARKING: "marking_skill",
    Intent.CURRICULUM_SEARCH: "curriculum_search_skill",
}


class SkillRegistry:
    """Stateless resolver from ``Intent`` to the registered skill name for it."""

    @classmethod
    def skill_name_for(cls, intent: Intent) -> str:
        """
        Return the registered skill name for *intent*.

        Raises:
            ValueError: If no skill name is registered for *intent* — this
                should be unreachable for any real ``Intent`` member; it
                exists to fail loudly rather than silently if the registry
                and the enum ever drift out of sync.
        """
        try:
            return _INTENT_SKILL_NAMES[intent]
        except KeyError as exc:
            raise ValueError(f"No skill registered for intent '{intent}'.") from exc

    @classmethod
    def all_intents(cls) -> list[Intent]:
        """Every ``Intent`` this registry has a skill name for."""
        return list(_INTENT_SKILL_NAMES.keys())
