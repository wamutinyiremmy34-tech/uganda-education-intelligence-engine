"""
BaseProgressRepository — abstract contract for storing ``ProgressSnapshot``s.

Snapshots are append-only records of what a session has covered so far —
no computation of mastery, grade, or "how well" a learner is doing lives
here or anywhere in this package (see the package README).
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.learning.models.models import ProgressSnapshot


class BaseProgressRepository(ABC):
    """Abstract repository for storing and retrieving ``ProgressSnapshot``s."""

    @abstractmethod
    def save(self, snapshot: ProgressSnapshot) -> ProgressSnapshot:
        """Append a new snapshot. Snapshots are never updated in place — only added."""
        ...

    @abstractmethod
    def list_for_session(self, session_id: str) -> list[ProgressSnapshot]:
        """Return every snapshot recorded for *session_id*, in the order they were saved."""
        ...

    @abstractmethod
    def latest_for_session(self, session_id: str) -> ProgressSnapshot | None:
        """Return the most recently saved snapshot for *session_id*, or ``None`` if none exist."""
        ...
