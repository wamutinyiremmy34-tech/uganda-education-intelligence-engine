"""
The Tutor Skill — the first concrete ``BaseSkill`` implementation in the
codebase.

See ``README.md`` for the full lifecycle. In short: ``TutorService`` never
bypasses the AI Orchestrator or the Retrieval Layer, never hardcodes an
LLM provider, and never hardcodes prompt content inline (see
``prompts/templates.py`` and ``prompts/builder.py``).
"""

from __future__ import annotations

from app.ai.skills.tutor.models.models import TutorContext, TutorRequest, TutorResponse
from app.ai.skills.tutor.prompts.builder import BaseTutorPromptBuilder, TutorPromptBuilder
from app.ai.skills.tutor.services.evaluator import TutorResponseEvaluator
from app.ai.skills.tutor.services.exceptions import (
    TutorLLMError,
    TutorPromptValidationError,
    TutorRequestValidationError,
    TutorRetrievalError,
    TutorSkillError,
)
from app.ai.skills.tutor.services.response_parser import ParsedTutorResponse, TutorResponseParser
from app.ai.skills.tutor.services.tutor_service import TutorService
from app.ai.skills.tutor.services.tutor_skill import TutorSkill

__all__ = [
    "BaseTutorPromptBuilder",
    "ParsedTutorResponse",
    "TutorContext",
    "TutorLLMError",
    "TutorPromptBuilder",
    "TutorPromptValidationError",
    "TutorRequest",
    "TutorRequestValidationError",
    "TutorResponse",
    "TutorResponseEvaluator",
    "TutorResponseParser",
    "TutorRetrievalError",
    "TutorService",
    "TutorSkill",
    "TutorSkillError",
]
