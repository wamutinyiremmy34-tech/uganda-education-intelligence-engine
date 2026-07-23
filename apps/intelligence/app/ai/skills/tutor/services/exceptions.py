"""Exception hierarchy for the Tutor Skill."""

from __future__ import annotations


class TutorSkillError(Exception):
    """Base class for every Tutor Skill error."""


class TutorRequestValidationError(TutorSkillError):
    """Raised when a ``TutorRequest`` fails a cross-field business rule."""


class TutorRetrievalError(TutorSkillError):
    """Raised when the injected Retrieval provider fails unexpectedly."""


class TutorLLMError(TutorSkillError):
    """Raised when the injected LLM provider fails unexpectedly."""


class TutorPromptValidationError(TutorSkillError):
    """Raised when the built prompt fails validation (empty, or missing the student's question) before being sent to the LLM."""
