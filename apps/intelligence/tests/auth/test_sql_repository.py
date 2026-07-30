"""Tests for app.auth.repository.sql.repository — SQLUserRepository/SQLRefreshTokenRepository."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from app.auth.models.enums import UserRole
from app.auth.repository.exceptions import DuplicateUserError, UserNotFoundError
from app.auth.repository.sql.repository import SQLRefreshTokenRepository, SQLUserRepository


class TestSQLUserRepository:
    def test_create_then_get_by_id_round_trips(self, db_session: Session) -> None:
        repo = SQLUserRepository(db_session)

        record = repo.create(email="Student@Example.com", name="A Student", hashed_password="hashed", role=UserRole.STUDENT)

        fetched = repo.get_by_id(record.user.id)
        assert fetched is not None
        assert fetched.user.email == "student@example.com"  # normalized lowercase
        assert fetched.hashed_password == "hashed"

    def test_get_by_email_is_case_insensitive(self, db_session: Session) -> None:
        repo = SQLUserRepository(db_session)
        repo.create(email="teacher@example.com", name="A Teacher", hashed_password="hashed", role=UserRole.TEACHER)

        assert repo.get_by_email("TEACHER@EXAMPLE.COM") is not None

    def test_duplicate_email_raises(self, db_session: Session) -> None:
        repo = SQLUserRepository(db_session)
        repo.create(email="dupe@example.com", name="First", hashed_password="hashed", role=UserRole.STUDENT)

        with pytest.raises(DuplicateUserError):
            repo.create(email="dupe@example.com", name="Second", hashed_password="hashed", role=UserRole.STUDENT)

    def test_get_by_id_unknown_returns_none(self, db_session: Session) -> None:
        repo = SQLUserRepository(db_session)
        assert repo.get_by_id("does-not-exist") is None

    def test_update_role_changes_the_stored_role(self, db_session: Session) -> None:
        repo = SQLUserRepository(db_session)
        record = repo.create(email="promote@example.com", name="Someone", hashed_password="h", role=UserRole.STUDENT)

        updated = repo.update_role(record.user.id, UserRole.ADMINISTRATOR)

        assert updated.user.role == UserRole.ADMINISTRATOR
        assert repo.get_by_id(record.user.id).user.role == UserRole.ADMINISTRATOR  # type: ignore[union-attr]

    def test_update_role_of_unknown_user_raises(self, db_session: Session) -> None:
        repo = SQLUserRepository(db_session)
        with pytest.raises(UserNotFoundError):
            repo.update_role("does-not-exist", UserRole.ADMINISTRATOR)

    def test_list_returns_every_user(self, db_session: Session) -> None:
        repo = SQLUserRepository(db_session)
        repo.create(email="a@example.com", name="A", hashed_password="h", role=UserRole.STUDENT)
        repo.create(email="b@example.com", name="B", hashed_password="h", role=UserRole.STUDENT)

        assert repo.count() == 2
        assert {r.user.email for r in repo.list()} == {"a@example.com", "b@example.com"}

    def test_exists_by_email(self, db_session: Session) -> None:
        repo = SQLUserRepository(db_session)
        assert repo.exists_by_email("nobody@example.com") is False
        repo.create(email="somebody@example.com", name="Somebody", hashed_password="h", role=UserRole.STUDENT)
        assert repo.exists_by_email("somebody@example.com") is True


class TestSQLRefreshTokenRepository:
    def _create_user(self, session: Session) -> str:
        return SQLUserRepository(session).create(
            email="owner@example.com", name="Owner", hashed_password="h", role=UserRole.STUDENT
        ).user.id

    def test_create_then_get_by_hash_round_trips(self, db_session: Session) -> None:
        user_id = self._create_user(db_session)
        repo = SQLRefreshTokenRepository(db_session)
        expires_at = datetime.now(tz=UTC) + timedelta(days=30)

        repo.create(token_id="token-1", user_id=user_id, token_hash="hash-abc", expires_at=expires_at)

        record = repo.get_by_hash("hash-abc")
        assert record is not None
        assert record.user_id == user_id
        assert record.is_revoked is False

    def test_revoke_marks_the_token_revoked(self, db_session: Session) -> None:
        user_id = self._create_user(db_session)
        repo = SQLRefreshTokenRepository(db_session)
        repo.create(token_id="token-2", user_id=user_id, token_hash="hash-xyz", expires_at=datetime.now(tz=UTC))

        repo.revoke("token-2")

        assert repo.get_by_hash("hash-xyz").is_revoked is True  # type: ignore[union-attr]

    def test_revoke_of_unknown_token_is_a_no_op(self, db_session: Session) -> None:
        repo = SQLRefreshTokenRepository(db_session)
        repo.revoke("does-not-exist")  # must not raise

    def test_revoke_all_for_user_revokes_every_active_token(self, db_session: Session) -> None:
        user_id = self._create_user(db_session)
        repo = SQLRefreshTokenRepository(db_session)
        repo.create(token_id="t1", user_id=user_id, token_hash="h1", expires_at=datetime.now(tz=UTC))
        repo.create(token_id="t2", user_id=user_id, token_hash="h2", expires_at=datetime.now(tz=UTC))

        repo.revoke_all_for_user(user_id)

        assert repo.get_by_hash("h1").is_revoked is True  # type: ignore[union-attr]
        assert repo.get_by_hash("h2").is_revoked is True  # type: ignore[union-attr]
