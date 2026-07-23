"""InMemoryProgressRepository — a list-backed BaseProgressRepository."""

from __future__ import annotations

from app.learning.models.models import ProgressSnapshot
from app.learning.progress.repository import BaseProgressRepository


class InMemoryProgressRepository(BaseProgressRepository):
    """In-memory ``BaseProgressRepository`` backed by a plain ``list``, keyed by session id."""

    def __init__(self) -> None:
        self._store: dict[str, list[ProgressSnapshot]] = {}

    def save(self, snapshot: ProgressSnapshot) -> ProgressSnapshot:
        self._store.setdefault(snapshot.session_id, []).append(snapshot)
        return snapshot

    def list_for_session(self, session_id: str) -> list[ProgressSnapshot]:
        return list(self._store.get(session_id, []))

    def latest_for_session(self, session_id: str) -> ProgressSnapshot | None:
        snapshots = self._store.get(session_id)
        return snapshots[-1] if snapshots else None
