"""InMemoryUserRepository / InMemoryRefreshTokenRepository — dict-backed, for tests."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from app.auth.models.enums import UserRole
from app.auth.repository.exceptions import DuplicateUserError, UserNotFoundError
from app.auth.repository.interfaces.repository import (
    BaseRefreshTokenRepository,
    BaseUserRepository,
    RefreshTokenRecord,
)
from app.auth.schemas.user import User, UserRecord


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


class InMemoryUserRepository(BaseUserRepository):
    """In-memory ``BaseUserRepository`` backed by a plain ``dict``."""

    def __init__(self) -> None:
        self._store: dict[str, UserRecord] = {}

    def create(self, *, email: str, name: str, hashed_password: str, role: UserRole) -> UserRecord:
        normalized = email.strip().lower()
        if self.exists_by_email(normalized):
            raise DuplicateUserError(normalized)
        now = _utcnow()
        user = User(
            id=str(uuid.uuid4()),
            email=normalized,
            name=name,
            role=role,
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        record = UserRecord(user=user, hashed_password=hashed_password)
        self._store[user.id] = record
        return record

    def get_by_id(self, user_id: str) -> UserRecord | None:
        return self._store.get(user_id)

    def get_by_email(self, email: str) -> UserRecord | None:
        normalized = email.strip().lower()
        return next((record for record in self._store.values() if record.user.email == normalized), None)

    def update_role(self, user_id: str, role: UserRole) -> UserRecord:
        existing = self._store.get(user_id)
        if existing is None:
            raise UserNotFoundError(user_id)
        updated_user = existing.user.model_copy(update={"role": role, "updated_at": _utcnow()})
        updated = UserRecord(user=updated_user, hashed_password=existing.hashed_password)
        self._store[user_id] = updated
        return updated

    def list(self) -> list[UserRecord]:
        return list(self._store.values())

    def exists_by_email(self, email: str) -> bool:
        return self.get_by_email(email) is not None

    def count(self) -> int:
        return len(self._store)


class InMemoryRefreshTokenRepository(BaseRefreshTokenRepository):
    """In-memory ``BaseRefreshTokenRepository`` backed by a plain ``dict``, keyed by ``token_id``."""

    def __init__(self) -> None:
        self._store: dict[str, RefreshTokenRecord] = {}

    def create(self, *, token_id: str, user_id: str, token_hash: str, expires_at: datetime) -> RefreshTokenRecord:
        record = RefreshTokenRecord(
            token_id=token_id,
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
            revoked_at=None,
            created_at=_utcnow(),
        )
        self._store[token_id] = record
        return record

    def get_by_hash(self, token_hash: str) -> RefreshTokenRecord | None:
        return next((record for record in self._store.values() if record.token_hash == token_hash), None)

    def revoke(self, token_id: str) -> None:
        existing = self._store.get(token_id)
        if existing is None or existing.is_revoked:
            return
        self._store[token_id] = RefreshTokenRecord(
            token_id=existing.token_id,
            user_id=existing.user_id,
            token_hash=existing.token_hash,
            expires_at=existing.expires_at,
            revoked_at=_utcnow(),
            created_at=existing.created_at,
        )

    def revoke_all_for_user(self, user_id: str) -> None:
        for token_id, record in list(self._store.items()):
            if record.user_id == user_id and not record.is_revoked:
                self.revoke(token_id)
