"""
SQLUserRepository / SQLRefreshTokenRepository — the production
``BaseUserRepository``/``BaseRefreshTokenRepository`` implementations,
backed by the ``users``/``refresh_tokens`` tables via an injected
SQLAlchemy ``Session`` (see ``app.api.dependencies.db`` for how the session
is constructed and scoped to one request).
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.models.enums import UserRole
from app.auth.models.orm import RefreshTokenORM, UserORM
from app.auth.repository.exceptions import DuplicateUserError, UserNotFoundError
from app.auth.repository.interfaces.repository import (
    BaseRefreshTokenRepository,
    BaseUserRepository,
    RefreshTokenRecord,
)
from app.auth.schemas.user import User, UserRecord


def _to_record(row: UserORM) -> UserRecord:
    return UserRecord(
        user=User(
            id=row.id,
            email=row.email,
            name=row.name,
            role=UserRole(row.role),
            is_active=row.is_active,
            created_at=row.created_at,
            updated_at=row.updated_at,
        ),
        hashed_password=row.hashed_password,
    )


def _to_token_record(row: RefreshTokenORM) -> RefreshTokenRecord:
    return RefreshTokenRecord(
        token_id=row.id,
        user_id=row.user_id,
        token_hash=row.token_hash,
        expires_at=row.expires_at,
        revoked_at=row.revoked_at,
        created_at=row.created_at,
    )


class SQLUserRepository(BaseUserRepository):
    """``BaseUserRepository`` backed by the ``users`` table."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, *, email: str, name: str, hashed_password: str, role: UserRole) -> UserRecord:
        normalized = email.strip().lower()
        row = UserORM(email=normalized, name=name, hashed_password=hashed_password, role=role.value)
        self._session.add(row)
        try:
            self._session.flush()
        except IntegrityError as exc:
            self._session.rollback()
            raise DuplicateUserError(normalized) from exc
        return _to_record(row)

    def get_by_id(self, user_id: str) -> UserRecord | None:
        row = self._session.get(UserORM, user_id)
        return _to_record(row) if row is not None else None

    def get_by_email(self, email: str) -> UserRecord | None:
        normalized = email.strip().lower()
        row = self._session.execute(select(UserORM).where(UserORM.email == normalized)).scalar_one_or_none()
        return _to_record(row) if row is not None else None

    def update_role(self, user_id: str, role: UserRole) -> UserRecord:
        row = self._session.get(UserORM, user_id)
        if row is None:
            raise UserNotFoundError(user_id)
        row.role = role.value
        self._session.flush()
        return _to_record(row)

    def list(self) -> list[UserRecord]:
        rows = self._session.execute(select(UserORM)).scalars().all()
        return [_to_record(row) for row in rows]

    def exists_by_email(self, email: str) -> bool:
        return self.get_by_email(email) is not None

    def count(self) -> int:
        return self._session.query(UserORM).count()


class SQLRefreshTokenRepository(BaseRefreshTokenRepository):
    """``BaseRefreshTokenRepository`` backed by the ``refresh_tokens`` table."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, *, token_id: str, user_id: str, token_hash: str, expires_at: datetime) -> RefreshTokenRecord:
        row = RefreshTokenORM(id=token_id, user_id=user_id, token_hash=token_hash, expires_at=expires_at)
        self._session.add(row)
        self._session.flush()
        return _to_token_record(row)

    def get_by_hash(self, token_hash: str) -> RefreshTokenRecord | None:
        row = self._session.execute(
            select(RefreshTokenORM).where(RefreshTokenORM.token_hash == token_hash)
        ).scalar_one_or_none()
        return _to_token_record(row) if row is not None else None

    def revoke(self, token_id: str) -> None:
        row = self._session.get(RefreshTokenORM, token_id)
        if row is None or row.revoked_at is not None:
            return
        row.revoked_at = datetime.now(tz=UTC)
        self._session.flush()

    def revoke_all_for_user(self, user_id: str) -> None:
        rows = (
            self._session.execute(
                select(RefreshTokenORM).where(
                    RefreshTokenORM.user_id == user_id, RefreshTokenORM.revoked_at.is_(None)
                )
            )
            .scalars()
            .all()
        )
        now = datetime.now(tz=UTC)
        for row in rows:
            row.revoked_at = now
        self._session.flush()
