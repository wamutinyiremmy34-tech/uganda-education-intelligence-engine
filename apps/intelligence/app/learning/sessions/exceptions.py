"""Learning Session repository exception hierarchy — mirrors app.knowledge.repository.exceptions."""

from __future__ import annotations


class LearningSessionError(Exception):
    """Base class for every error raised by a session repository."""


class DuplicateSessionError(LearningSessionError):
    """Raised by ``create()`` when a session with the same id already exists."""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        super().__init__(f"LearningSession '{session_id}' already exists.")


class SessionNotFoundError(LearningSessionError):
    """Raised by ``update()``/``get_by_id()``-dependent operations when a session id is unknown."""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        super().__init__(f"LearningSession '{session_id}' was not found.")
