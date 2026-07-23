"""InMemorySessionRepository — a dict-backed BaseSessionRepository, for tests and request-scoped use."""

from __future__ import annotations

from datetime import UTC, datetime

from app.learning.models.models import LearningSession
from app.learning.sessions.exceptions import DuplicateSessionError, SessionNotFoundError
from app.learning.sessions.repository import BaseSessionRepository


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


class InMemorySessionRepository(BaseSessionRepository):
    """In-memory ``BaseSessionRepository`` backed by a plain ``dict``."""

    def __init__(self) -> None:
        self._store: dict[str, LearningSession] = {}

    def create(self, session: LearningSession) -> LearningSession:
        if session.session_id in self._store:
            raise DuplicateSessionError(session.session_id)
        self._store[session.session_id] = session
        return session

    def get_by_id(self, session_id: str) -> LearningSession | None:
        return self._store.get(session_id)

    def update(self, session: LearningSession) -> LearningSession:
        if session.session_id not in self._store:
            raise SessionNotFoundError(session.session_id)
        updated = session.model_copy(update={"updated_at": _utcnow()})
        self._store[session.session_id] = updated
        return updated

    def delete(self, session_id: str) -> bool:
        return self._store.pop(session_id, None) is not None

    def list_by_student(self, student_id: str) -> list[LearningSession]:
        return [session for session in self._store.values() if session.student_id == student_id]

    def exists(self, session_id: str) -> bool:
        return session_id in self._store
