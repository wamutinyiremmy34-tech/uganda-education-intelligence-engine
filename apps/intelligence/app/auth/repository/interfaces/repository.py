"""
BaseUserRepository / BaseRefreshTokenRepository — abstract contracts for
storing accounts and their refresh tokens.

Concrete backends: ``app.auth.repository.sql.repository`` (production,
Postgres/SQLite via SQLAlchemy) and ``app.auth.repository.memory.repository``
(in-memory, for fast unit tests) — mirrors every other repository pair in
this codebase, e.g. ``app.knowledge.repository``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

from app.auth.models.enums import UserRole
from app.auth.schemas.user import UserRecord


class BaseUserRepository(ABC):
    """Abstract repository for storing and retrieving user accounts."""

    @abstractmethod
    def create(self, *, email: str, name: str, hashed_password: str, role: UserRole) -> UserRecord:
        """
        Persist a new user.

        Raises:
            DuplicateUserError: If a user with this email already exists.
        """
        ...

    @abstractmethod
    def get_by_id(self, user_id: str) -> UserRecord | None:
        """Return the user with the given id, or ``None`` if not found."""
        ...

    @abstractmethod
    def get_by_email(self, email: str) -> UserRecord | None:
        """Return the user with the given email (case-insensitive), or ``None`` if not found."""
        ...

    @abstractmethod
    def update_role(self, user_id: str, role: UserRole) -> UserRecord:
        """
        Update *user_id*'s role.

        Raises:
            UserNotFoundError: If no user with this id is stored.
        """
        ...

    @abstractmethod
    def list(self) -> list[UserRecord]:
        """Return every stored user."""
        ...

    @abstractmethod
    def exists_by_email(self, email: str) -> bool:
        """True if a user with this email (case-insensitive) is stored."""
        ...

    @abstractmethod
    def count(self) -> int:
        """Number of stored users."""
        ...


@dataclass(frozen=True)
class RefreshTokenRecord:
    token_id: str
    user_id: str
    token_hash: str
    expires_at: datetime
    revoked_at: datetime | None
    created_at: datetime

    @property
    def is_revoked(self) -> bool:
        return self.revoked_at is not None


class BaseRefreshTokenRepository(ABC):
    """Abstract repository for storing and revoking refresh tokens."""

    @abstractmethod
    def create(self, *, token_id: str, user_id: str, token_hash: str, expires_at: datetime) -> RefreshTokenRecord:
        """Persist a newly issued refresh token."""
        ...

    @abstractmethod
    def get_by_hash(self, token_hash: str) -> RefreshTokenRecord | None:
        """Return the refresh token record matching *token_hash*, or ``None`` if unknown."""
        ...

    @abstractmethod
    def revoke(self, token_id: str) -> None:
        """Mark one refresh token as revoked. A no-op if already revoked or unknown."""
        ...

    @abstractmethod
    def revoke_all_for_user(self, user_id: str) -> None:
        """Revoke every refresh token belonging to *user_id* (e.g. on password change or 'log out everywhere')."""
        ...
