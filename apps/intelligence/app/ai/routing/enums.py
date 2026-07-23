"""
Intent — the controlled vocabulary of request intents the orchestrator can
route to.
"""

from enum import StrEnum


class Intent(StrEnum):
    """
    The AI capabilities the orchestrator is architected to route between.

    No intent here has an implementation behind it yet — see
    ``app.ai.skills`` and the package README. Adding a new intent is a
    single new enum member plus a corresponding entry in
    ``app.ai.skills.registry.SkillRegistry``; nothing else needs to change.
    """

    TUTOR = "tutor"
    CBT = "cbt"
    REVISION = "revision"
    LESSON_PLANNING = "lesson_planning"
    QUESTION_ANSWERING = "question_answering"
    CONTENT_SUMMARIZATION = "content_summarization"
    MARKING = "marking"
    CURRICULUM_SEARCH = "curriculum_search"
