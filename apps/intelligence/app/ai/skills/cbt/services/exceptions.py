"""Exception hierarchy for the CBT Skill."""

from __future__ import annotations


class CBTSkillError(Exception):
    """Base class for every CBT Skill error."""


class CBTGenerationError(CBTSkillError):
    """Raised when no eligible questions could be found for a CBTRequest."""


class CBTNotFoundError(CBTSkillError):
    """Raised when a submission references an unknown or expired ``cbt_id``."""

    def __init__(self, cbt_id: str) -> None:
        self.cbt_id = cbt_id
        super().__init__(f"No generated CBT found for id '{cbt_id}' — it may have expired or never existed.")


class CBTRetrievalError(CBTSkillError):
    """Raised when the injected Retrieval provider fails unexpectedly."""
