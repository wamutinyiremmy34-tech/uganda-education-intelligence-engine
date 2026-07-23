"""
BaseSessionRepository — the abstract contract every session storage
backend must implement. Mirrors ``app.knowledge.repository.interfaces.
repository.KnowledgeRepository``'s shape (create/get/update/delete/list),
applied to ``LearningSession`` instead of CKOs.

No business logic here — no pedagogy, no scoring. Just persistence.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.learning.models.models import LearningSession


class BaseSessionRepository(ABC):
    """Abstract repository for storing and retrieving ``LearningSession``s."""

    @abstractmethod
    def create(self, session: LearningSession) -> LearningSession:
        """
        Persist a new session.

        Raises:
            DuplicateSessionError: If a session with the same ``session_id`` already exists.
        """
        ...

    @abstractmethod
    def get_by_id(self, session_id: str) -> LearningSession | None:
        """Return the session with the given id, or ``None`` if not found."""
        ...

    @abstractmethod
    def update(self, session: LearningSession) -> LearningSession:
        """
        Overwrite an existing session with a new revision of itself.

        Raises:
            SessionNotFoundError: If no session with this ``session_id`` is stored yet.
        """
        ...

    @abstractmethod
    def delete(self, session_id: str) -> bool:
        """Delete the session with the given id. Returns True if it existed."""
        ...

    @abstractmethod
    def list_by_student(self, student_id: str) -> list[LearningSession]:
        """Return every stored session for *student_id*, in no particular order."""
        ...

    @abstractmethod
    def exists(self, session_id: str) -> bool:
        """True if a session with this id is stored."""
        ...
