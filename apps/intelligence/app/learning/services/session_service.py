"""
SessionService — the Learning Session module's facade.

Supports exactly what the task specifies: session creation, retrieval,
update, conversation history, current curriculum metadata, and current
topic tracking. Every collaborator is constructor-injected, defaulting to
the in-memory implementations — no pedagogy, no scoring, no LLM calls;
this is orchestration over repositories, the same kind of "architecture,
not business logic" role ``KnowledgeRepositoryService`` played for the
Knowledge Repository milestone.
"""

from __future__ import annotations

from datetime import UTC, datetime

from app.learning.history.service import ConversationHistoryService
from app.learning.models.models import (
    ConversationTurn,
    LearningSession,
    ProgressSnapshot,
    SessionContext,
    SessionStatus,
)
from app.learning.progress.memory import InMemoryProgressRepository
from app.learning.progress.repository import BaseProgressRepository
from app.learning.sessions.exceptions import SessionNotFoundError
from app.learning.sessions.memory import InMemorySessionRepository
from app.learning.sessions.repository import BaseSessionRepository


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


class SessionService:
    def __init__(
        self,
        session_repository: BaseSessionRepository | None = None,
        progress_repository: BaseProgressRepository | None = None,
        history_service: ConversationHistoryService | None = None,
    ) -> None:
        self._sessions = session_repository or InMemorySessionRepository()
        self._progress = progress_repository or InMemoryProgressRepository()
        self._history = history_service or ConversationHistoryService()

    # ── Session creation / retrieval ─────────────────────────────────────

    def create_session(
        self, *, student_id: str | None = None, context: SessionContext | None = None
    ) -> LearningSession:
        session = LearningSession(student_id=student_id, context=context or SessionContext())
        return self._sessions.create(session)

    def get_session(self, session_id: str) -> LearningSession | None:
        return self._sessions.get_by_id(session_id)

    def list_sessions_for_student(self, student_id: str) -> list[LearningSession]:
        return self._sessions.list_by_student(student_id)

    # ── Curriculum metadata / current topic tracking ─────────────────────

    def update_context(self, session_id: str, context: SessionContext) -> LearningSession:
        session = self._require_session(session_id)
        return self._sessions.update(session.model_copy(update={"context": context}))

    def set_current_topic(self, session_id: str, topic_code: str) -> LearningSession:
        session = self._require_session(session_id)
        new_context = session.context.model_copy(update={"current_topic_code": topic_code})
        return self.update_context(session_id, new_context)

    # ── Conversation history ──────────────────────────────────────────────

    def append_turn(self, session_id: str, turn: ConversationTurn) -> LearningSession:
        session = self._require_session(session_id)
        updated = self._history.append_turn(session, turn)
        return self._sessions.update(updated)

    def get_history(self, session_id: str, *, limit: int | None = None) -> list[ConversationTurn]:
        session = self._require_session(session_id)
        return self._history.get_history(session, limit=limit)

    # ── Lifecycle ──────────────────────────────────────────────────────────

    def end_session(self, session_id: str, *, status: SessionStatus = SessionStatus.COMPLETED) -> LearningSession:
        session = self._require_session(session_id)
        return self._sessions.update(session.model_copy(update={"status": status, "ended_at": _utcnow()}))

    # ── Progress ────────────────────────────────────────────────────────────

    def record_progress(
        self,
        session_id: str,
        *,
        objective_codes_covered: list[str] | None = None,
        metadata: dict[str, object] | None = None,
    ) -> ProgressSnapshot:
        session = self._require_session(session_id)
        snapshot = ProgressSnapshot(
            session_id=session_id,
            topic_code=session.context.current_topic_code,
            objective_codes_covered=objective_codes_covered or [],
            turns_completed=len(session.history),
            metadata=metadata or {},
        )
        return self._progress.save(snapshot)

    def latest_progress(self, session_id: str) -> ProgressSnapshot | None:
        return self._progress.latest_for_session(session_id)

    def _require_session(self, session_id: str) -> LearningSession:
        session = self._sessions.get_by_id(session_id)
        if session is None:
            raise SessionNotFoundError(session_id)
        return session
