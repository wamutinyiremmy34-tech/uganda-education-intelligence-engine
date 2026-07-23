"""
ConversationHistoryService — appends and retrieves ``ConversationTurn``s
for a ``LearningSession``.

Pure bookkeeping: appends a turn to ``LearningSession.history`` and bumps
``updated_at``. No summarisation, no truncation policy, no LLM call —
mirrors ``app.ai.models.models.ConversationContext.history_summary``,
which is explicitly "a placeholder for future conversation-history
summarisation — not populated here."
"""

from __future__ import annotations

from app.learning.models.models import ConversationTurn, LearningSession


class ConversationHistoryService:
    """Stateless helper for appending to and reading a session's conversation history."""

    def append_turn(self, session: LearningSession, turn: ConversationTurn) -> LearningSession:
        """Return a new ``LearningSession`` with *turn* appended to its history."""
        return session.model_copy(update={"history": [*session.history, turn]})

    def get_history(self, session: LearningSession, *, limit: int | None = None) -> list[ConversationTurn]:
        """
        Return *session*'s conversation history, oldest first.

        Args:
            limit: If given, return only the most recent *limit* turns.
        """
        if limit is None:
            return list(session.history)
        return list(session.history[-limit:])

    def next_turn_index(self, session: LearningSession) -> int:
        """The turn_index the next appended ``ConversationTurn`` should use."""
        return len(session.history)
