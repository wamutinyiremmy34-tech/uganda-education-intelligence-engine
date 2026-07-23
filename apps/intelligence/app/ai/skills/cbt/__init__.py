"""
The CBT (Computer-Based Test) Skill — the second concrete ``BaseSkill``
implementation in the codebase (after the Tutor Skill).

See ``README.md`` for the full design. In short: ``CBTService`` never
bypasses the AI Orchestrator or the Retrieval Layer, and deliberately
never calls an LLM — every question is sourced from ``AssessmentItem``s
already authored on CKOs, and marking is a deterministic comparison
against their known ``correct_answer``.
"""

from __future__ import annotations

from app.ai.skills.cbt.models.models import (
    CBTAnswer,
    CBTQuestion,
    CBTQuestionResult,
    CBTRequest,
    CBTResponse,
    CBTResult,
    CBTSubmission,
)
from app.ai.skills.cbt.services.cbt_service import CBTService
from app.ai.skills.cbt.services.cbt_skill import CBTSkill
from app.ai.skills.cbt.services.exceptions import (
    CBTGenerationError,
    CBTNotFoundError,
    CBTRetrievalError,
    CBTSkillError,
)

__all__ = [
    "CBTAnswer",
    "CBTGenerationError",
    "CBTNotFoundError",
    "CBTQuestion",
    "CBTQuestionResult",
    "CBTRequest",
    "CBTResponse",
    "CBTResult",
    "CBTRetrievalError",
    "CBTService",
    "CBTSkill",
    "CBTSkillError",
    "CBTSubmission",
]
