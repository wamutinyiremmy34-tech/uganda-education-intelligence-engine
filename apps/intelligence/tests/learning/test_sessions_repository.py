"""Tests for InMemorySessionRepository."""

from __future__ import annotations

import pytest

from app.learning.models.models import LearningSession
from app.learning.sessions.exceptions import DuplicateSessionError, SessionNotFoundError
from app.learning.sessions.memory import InMemorySessionRepository


class TestInMemorySessionRepository:
    def test_create_then_get_by_id(self) -> None:
        repo = InMemorySessionRepository()
        session = LearningSession(student_id="s1")

        repo.create(session)

        assert repo.get_by_id(session.session_id) == session

    def test_get_by_id_of_unknown_session_returns_none(self) -> None:
        assert InMemorySessionRepository().get_by_id("nope") is None

    def test_create_twice_raises_duplicate(self) -> None:
        repo = InMemorySessionRepository()
        session = LearningSession(student_id="s1")
        repo.create(session)

        with pytest.raises(DuplicateSessionError):
            repo.create(session)

    def test_update_of_unknown_session_raises_not_found(self) -> None:
        repo = InMemorySessionRepository()

        with pytest.raises(SessionNotFoundError):
            repo.update(LearningSession(student_id="s1"))

    def test_update_bumps_updated_at(self) -> None:
        repo = InMemorySessionRepository()
        session = LearningSession(student_id="s1")
        repo.create(session)

        updated = repo.update(session)

        assert updated.updated_at >= session.updated_at

    def test_delete_returns_true_when_it_existed(self) -> None:
        repo = InMemorySessionRepository()
        session = LearningSession(student_id="s1")
        repo.create(session)

        assert repo.delete(session.session_id) is True
        assert repo.get_by_id(session.session_id) is None

    def test_delete_of_unknown_session_returns_false(self) -> None:
        assert InMemorySessionRepository().delete("nope") is False

    def test_list_by_student_only_returns_that_students_sessions(self) -> None:
        repo = InMemorySessionRepository()
        mine = LearningSession(student_id="s1")
        other = LearningSession(student_id="s2")
        repo.create(mine)
        repo.create(other)

        results = repo.list_by_student("s1")

        assert results == [mine]

    def test_exists(self) -> None:
        repo = InMemorySessionRepository()
        session = LearningSession(student_id="s1")

        assert repo.exists(session.session_id) is False
        repo.create(session)
        assert repo.exists(session.session_id) is True
