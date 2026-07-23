"""Tests for InMemoryProgressRepository."""

from __future__ import annotations

from app.learning.models.models import ProgressSnapshot
from app.learning.progress.memory import InMemoryProgressRepository


class TestInMemoryProgressRepository:
    def test_list_for_session_returns_empty_when_none_saved(self) -> None:
        assert InMemoryProgressRepository().list_for_session("s1") == []

    def test_latest_for_session_returns_none_when_none_saved(self) -> None:
        assert InMemoryProgressRepository().latest_for_session("s1") is None

    def test_save_then_list_returns_it_in_order(self) -> None:
        repo = InMemoryProgressRepository()
        first = ProgressSnapshot(session_id="s1", turns_completed=1)
        second = ProgressSnapshot(session_id="s1", turns_completed=2)

        repo.save(first)
        repo.save(second)

        assert repo.list_for_session("s1") == [first, second]

    def test_latest_for_session_returns_the_most_recently_saved(self) -> None:
        repo = InMemoryProgressRepository()
        repo.save(ProgressSnapshot(session_id="s1", turns_completed=1))
        latest = ProgressSnapshot(session_id="s1", turns_completed=2)
        repo.save(latest)

        assert repo.latest_for_session("s1") == latest

    def test_snapshots_are_isolated_per_session(self) -> None:
        repo = InMemoryProgressRepository()
        repo.save(ProgressSnapshot(session_id="s1", turns_completed=1))

        assert repo.list_for_session("s2") == []
