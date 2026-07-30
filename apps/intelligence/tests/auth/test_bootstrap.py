"""Tests for app.auth.services.bootstrap.ensure_superadmin_exists."""

from __future__ import annotations

from app.auth.models.enums import UserRole
from app.auth.repository.memory.repository import InMemoryUserRepository
from app.auth.services.bootstrap import ensure_superadmin_exists
from app.config.settings import Settings


class TestEnsureSuperadminExists:
    def test_does_nothing_when_credentials_are_not_configured(self) -> None:
        settings = Settings(SUPERADMIN_EMAIL="", SUPERADMIN_PASSWORD="")
        repo = InMemoryUserRepository()

        ensure_superadmin_exists(settings, repo)

        assert repo.count() == 0

    def test_creates_a_super_administrator_when_configured(self) -> None:
        settings = Settings(SUPERADMIN_EMAIL="root@example.com", SUPERADMIN_PASSWORD="a-strong-password")
        repo = InMemoryUserRepository()

        ensure_superadmin_exists(settings, repo)

        record = repo.get_by_email("root@example.com")
        assert record is not None
        assert record.user.role == UserRole.SUPER_ADMINISTRATOR

    def test_is_idempotent_across_repeated_calls(self) -> None:
        settings = Settings(SUPERADMIN_EMAIL="root@example.com", SUPERADMIN_PASSWORD="a-strong-password")
        repo = InMemoryUserRepository()

        ensure_superadmin_exists(settings, repo)
        ensure_superadmin_exists(settings, repo)

        assert repo.count() == 1

    def test_does_not_create_a_second_super_administrator_once_one_exists(self) -> None:
        settings = Settings(SUPERADMIN_EMAIL="second-root@example.com", SUPERADMIN_PASSWORD="a-strong-password")
        repo = InMemoryUserRepository()
        repo.create(email="existing-root@example.com", name="Existing Root", hashed_password="h", role=UserRole.SUPER_ADMINISTRATOR)

        ensure_superadmin_exists(settings, repo)

        assert repo.count() == 1
        assert repo.get_by_email("second-root@example.com") is None

    def test_promotes_an_existing_matching_user_instead_of_creating_a_duplicate(self) -> None:
        settings = Settings(SUPERADMIN_EMAIL="promote-me@example.com", SUPERADMIN_PASSWORD="a-strong-password")
        repo = InMemoryUserRepository()
        repo.create(email="promote-me@example.com", name="Promote Me", hashed_password="h", role=UserRole.STUDENT)

        ensure_superadmin_exists(settings, repo)

        assert repo.count() == 1
        assert repo.get_by_email("promote-me@example.com").user.role == UserRole.SUPER_ADMINISTRATOR  # type: ignore[union-attr]
