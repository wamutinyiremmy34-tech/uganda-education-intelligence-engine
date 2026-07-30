"""
Tests for app.auth.services.auth_service.AuthService, using
InMemoryUserRepository/InMemoryRefreshTokenRepository (fast, no database) —
SQL-backed repository behaviour itself is covered by test_sql_repository.py.
"""

from __future__ import annotations

import pytest

from app.auth.models.enums import UserRole
from app.auth.repository.memory.repository import InMemoryRefreshTokenRepository, InMemoryUserRepository
from app.auth.services.auth_service import AuthService
from app.auth.services.exceptions import (
    InactiveUserError,
    InvalidAccessTokenError,
    InvalidCredentialsError,
    InvalidRefreshTokenError,
    UserAlreadyExistsError,
)
from app.config.settings import Settings


@pytest.fixture()
def settings() -> Settings:
    return Settings(SECRET_KEY="a-perfectly-fine-test-signing-key-value")


@pytest.fixture()
def service(settings: Settings) -> AuthService:
    return AuthService(settings, InMemoryUserRepository(), InMemoryRefreshTokenRepository())


class TestRegister:
    def test_always_creates_a_student_regardless_of_requested_role(self, service: AuthService) -> None:
        user = service.register(email="new@example.com", name="New Person", password="password123")
        assert user.role == UserRole.STUDENT

    def test_duplicate_email_raises(self, service: AuthService) -> None:
        service.register(email="dupe@example.com", name="First", password="password123")
        with pytest.raises(UserAlreadyExistsError):
            service.register(email="dupe@example.com", name="Second", password="password123")


class TestLogin:
    def test_correct_credentials_return_a_user_and_tokens(self, service: AuthService) -> None:
        service.register(email="login@example.com", name="Login Person", password="correct-password")

        user, tokens = service.login(email="login@example.com", password="correct-password")

        assert user.email == "login@example.com"
        assert tokens.access_token
        assert tokens.refresh_token
        assert tokens.token_type == "bearer"

    def test_wrong_password_raises_invalid_credentials(self, service: AuthService) -> None:
        service.register(email="wrongpw@example.com", name="Someone", password="correct-password")
        with pytest.raises(InvalidCredentialsError):
            service.login(email="wrongpw@example.com", password="wrong-password")

    def test_unknown_email_raises_the_same_invalid_credentials_error(self, service: AuthService) -> None:
        # Same exception/message as a wrong password — see
        # InvalidCredentialsError's docstring (never reveal which was wrong).
        with pytest.raises(InvalidCredentialsError):
            service.login(email="nobody@example.com", password="anything")

    def test_inactive_user_raises_inactive_user_error(self, service: AuthService, settings: Settings) -> None:
        user = service.register(email="inactive@example.com", name="Inactive", password="password123")
        # Simulate deactivation directly via the repository (no public API
        # for this yet — see the module docstring's disclosed scope).
        deactivated = user.model_copy(update={"is_active": False})
        service._users._store[user.id].user = deactivated  # type: ignore[attr-defined]

        with pytest.raises(InactiveUserError):
            service.login(email="inactive@example.com", password="password123")


class TestRefresh:
    def test_rotates_the_refresh_token_and_returns_a_new_pair(self, service: AuthService) -> None:
        service.register(email="rotate@example.com", name="R", password="password123")
        _, tokens = service.login(email="rotate@example.com", password="password123")

        new_tokens = service.refresh(tokens.refresh_token)

        assert new_tokens.access_token != tokens.access_token
        assert new_tokens.refresh_token != tokens.refresh_token

    def test_a_used_refresh_token_cannot_be_reused(self, service: AuthService) -> None:
        service.register(email="reuse@example.com", name="R", password="password123")
        _, tokens = service.login(email="reuse@example.com", password="password123")

        service.refresh(tokens.refresh_token)

        with pytest.raises(InvalidRefreshTokenError):
            service.refresh(tokens.refresh_token)

    def test_garbage_token_raises(self, service: AuthService) -> None:
        with pytest.raises(InvalidRefreshTokenError):
            service.refresh("not-a-real-token")


class TestLogout:
    def test_revoked_refresh_token_can_no_longer_be_used(self, service: AuthService) -> None:
        service.register(email="logout@example.com", name="L", password="password123")
        _, tokens = service.login(email="logout@example.com", password="password123")

        service.logout(tokens.refresh_token)

        with pytest.raises(InvalidRefreshTokenError):
            service.refresh(tokens.refresh_token)

    def test_logout_of_an_already_invalid_token_does_not_raise(self, service: AuthService) -> None:
        service.logout("not-a-real-token")  # must not raise — idempotent


class TestGetCurrentUser:
    def test_valid_access_token_resolves_to_the_user(self, service: AuthService) -> None:
        service.register(email="me@example.com", name="Me", password="password123")
        _, tokens = service.login(email="me@example.com", password="password123")

        user = service.get_current_user(tokens.access_token)

        assert user.email == "me@example.com"

    def test_a_refresh_token_is_rejected_as_an_access_token(self, service: AuthService) -> None:
        service.register(email="mix@example.com", name="Mix", password="password123")
        _, tokens = service.login(email="mix@example.com", password="password123")

        with pytest.raises(InvalidAccessTokenError):
            service.get_current_user(tokens.refresh_token)

    def test_garbage_token_raises(self, service: AuthService) -> None:
        with pytest.raises(InvalidAccessTokenError):
            service.get_current_user("not-a-real-token")


class TestSetRole:
    def test_updates_the_stored_role(self, service: AuthService) -> None:
        user = service.register(email="promote@example.com", name="P", password="password123")

        updated = service.set_role(user.id, UserRole.ADMINISTRATOR)

        assert updated.role == UserRole.ADMINISTRATOR
