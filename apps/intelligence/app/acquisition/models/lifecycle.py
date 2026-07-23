"""
LifecycleState — the eleven acquisition lifecycle states, and the
explicit state machine governing which transitions are valid.

No ``REJECTED`` state exists: the task specifies exactly these eleven
states. A job that fails validation, extraction, generation, or quality
review simply never advances past its last successfully completed
state — the *reason* is recorded on the job's own ``errors`` list (for
pipeline-stage failures) or in ``app.quality.review``'s review history
(for a human reviewer's rejection at ``PENDING_REVIEW``), rather than by
inventing a twelfth enum member. See the package README.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, Field


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


class LifecycleState(StrEnum):
    UPLOADED = "uploaded"
    VALIDATED = "validated"
    EXTRACTED = "extracted"
    CLEANED = "cleaned"
    DETECTED = "detected"
    GENERATED = "generated"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    EMBEDDED = "embedded"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class LifecycleTransition(BaseModel):
    """One recorded state change in a job's history."""

    model_config = {"frozen": True}

    state: LifecycleState
    occurred_at: datetime = Field(default_factory=_utcnow)
    note: str | None = Field(default=None, max_length=500)


# Stages before APPROVED are strictly linear — each pipeline stage must
# complete in order. From APPROVED onward, ARCHIVED is reachable from any
# "live" state (a document can be retired at any point after approval),
# matching real-world archival, not just an assembly line.
_ALLOWED_TRANSITIONS: dict[LifecycleState, frozenset[LifecycleState]] = {
    LifecycleState.UPLOADED: frozenset({LifecycleState.VALIDATED}),
    LifecycleState.VALIDATED: frozenset({LifecycleState.EXTRACTED}),
    LifecycleState.EXTRACTED: frozenset({LifecycleState.CLEANED}),
    LifecycleState.CLEANED: frozenset({LifecycleState.DETECTED}),
    LifecycleState.DETECTED: frozenset({LifecycleState.GENERATED}),
    LifecycleState.GENERATED: frozenset({LifecycleState.PENDING_REVIEW}),
    LifecycleState.PENDING_REVIEW: frozenset({LifecycleState.APPROVED}),
    LifecycleState.APPROVED: frozenset({LifecycleState.EMBEDDED, LifecycleState.ARCHIVED}),
    LifecycleState.EMBEDDED: frozenset({LifecycleState.PUBLISHED, LifecycleState.ARCHIVED}),
    LifecycleState.PUBLISHED: frozenset({LifecycleState.ARCHIVED}),
    LifecycleState.ARCHIVED: frozenset(),
}


class InvalidTransitionError(Exception):
    """Raised when a lifecycle transition is not permitted."""

    def __init__(self, current: LifecycleState, target: LifecycleState) -> None:
        self.current = current
        self.target = target
        super().__init__(f"Cannot transition from '{current.value}' to '{target.value}'.")


class LifecycleStateMachine:
    """Stateless validator/executor for ``LifecycleState`` transitions."""

    @staticmethod
    def can_transition(current: LifecycleState, target: LifecycleState) -> bool:
        return target in _ALLOWED_TRANSITIONS[current]

    @staticmethod
    def transition(current: LifecycleState, target: LifecycleState) -> LifecycleState:
        """
        Return *target* if the transition from *current* is valid.

        Raises:
            InvalidTransitionError: If the transition is not permitted.
        """
        if not LifecycleStateMachine.can_transition(current, target):
            raise InvalidTransitionError(current, target)
        return target
