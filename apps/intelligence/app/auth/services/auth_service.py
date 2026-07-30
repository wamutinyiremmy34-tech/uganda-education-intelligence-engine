"""
AuthService — registration, login, token refresh, logout, current-user
lookup, and role management.

Composes the injected security primitives (``app.auth.security.password``,
``app.auth.security.jwt`` — stateless crypto) with the injected user/
refresh-token repositories (storage) — the same "service composes injected
repositories" shape as every other service in this codebase (compare
``app.acquisition.services.acquisition_service.AcquisitionService``,
``app.ai.skills.cbt.services.cbt_service.CBTService``).
"""

from __future__ import annotations

from dataclasses import dataclass

from app.auth.models.enums import UserRole
from app.auth.repository.exceptions import DuplicateUserError
from app.auth.repository.interfaces.repository import BaseRefreshTokenRepository, BaseUserRepository
from app.auth.schemas.user import User
from app.auth.security import jwt as jwt_security
from app.auth.security.password import hash_password, verify_password
from app.auth.services.exceptions import (
    InactiveUserError,
    InvalidAccessTokenError,
    InvalidCredentialsError,
    InvalidRefreshTokenError,
    UserAlreadyExistsError,
)
from app.config.settings import Settings
from app.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class TokenPair:
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class AuthService:
    def __init__(
        self,
        settings: Settings,
        user_repository: BaseUserRepository,
        refresh_token_repository: BaseRefreshTokenRepository,
    ) -> None:
        self._settings = settings
        self._users = user_repository
        self._refresh_tokens = refresh_token_repository

    # ── Registration ──────────────────────────────────────────────────────

    def register(self, *, email: str, name: str, password: str, role: UserRole = UserRole.STUDENT) -> User:
        """
        Create a new account.

        Self-service registration always creates a ``STUDENT`` — the
        default parameter exists for the superadmin bootstrap
        (``app.auth.services.bootstrap``) and role-management call sites
        only. A caller can never elevate their own role at sign-up; only
        ``AuthService.set_role`` (itself role-gated at the route layer, see
        ``app.api.v1.auth.routes``) can promote a user afterwards. This is
        the fix for the "any user can self-assign role: admin" gap
        identified in the pre-implementation deployment audit.
        """
        try:
            record = self._users.create(
                email=email, name=name, hashed_password=hash_password(password), role=role
            )
        except DuplicateUserError as exc:
            raise UserAlreadyExistsError(email) from exc
        logger.info("auth.user_registered", user_id=record.user.id, role=record.user.role.value)
        return record.user

    # ── Login / logout ────────────────────────────────────────────────────

    def authenticate(self, *, email: str, password: str) -> User:
        record = self._users.get_by_email(email)
        if record is None or not verify_password(password, record.hashed_password):
            # Constant-shape failure regardless of which part was wrong —
            # see InvalidCredentialsError's docstring.
            raise InvalidCredentialsError()
        if not record.user.is_active:
            raise InactiveUserError()
        return record.user

    def issue_tokens(self, user: User) -> TokenPair:
        access_token = jwt_security.create_access_token(self._settings, user_id=user.id, role=user.role)
        refresh_token, jti, expires_at = jwt_security.create_refresh_token(
            self._settings, user_id=user.id, role=user.role
        )
        self._refresh_tokens.create(
            token_id=jti,
            user_id=user.id,
            token_hash=jwt_security.hash_token(refresh_token),
            expires_at=expires_at,
        )
        return TokenPair(access_token=access_token, refresh_token=refresh_token)

    def login(self, *, email: str, password: str) -> tuple[User, TokenPair]:
        user = self.authenticate(email=email, password=password)
        tokens = self.issue_tokens(user)
        logger.info("auth.login", user_id=user.id)
        return user, tokens

    def refresh(self, refresh_token: str) -> TokenPair:
        """
        Rotate a refresh token: verify it, revoke it, issue a brand new
        access+refresh pair.

        Rotation (rather than reusing the same refresh token until it
        naturally expires) means a stolen-and-replayed refresh token stops
        working the moment its legitimate owner uses it again — the used
        token is revoked immediately, so a subsequent replay attempt with
        the same token fails ``get_by_hash``/``is_revoked`` below.
        """
        try:
            payload = jwt_security.decode_token(
                self._settings, refresh_token, expected_type=jwt_security.TokenType.REFRESH
            )
        except jwt_security.InvalidTokenError as exc:
            raise InvalidRefreshTokenError() from exc

        record = self._refresh_tokens.get_by_hash(jwt_security.hash_token(refresh_token))
        if record is None or record.is_revoked:
            raise InvalidRefreshTokenError()

        user_record = self._users.get_by_id(payload.user_id)
        if user_record is None or not user_record.user.is_active:
            raise InvalidRefreshTokenError()

        self._refresh_tokens.revoke(record.token_id)
        tokens = self.issue_tokens(user_record.user)
        logger.info("auth.token_refreshed", user_id=user_record.user.id)
        return tokens

    def logout(self, refresh_token: str) -> None:
        """Revoke one refresh token. Always succeeds, even for an already-invalid token — logout is idempotent."""
        try:
            payload = jwt_security.decode_token(
                self._settings, refresh_token, expected_type=jwt_security.TokenType.REFRESH
            )
        except jwt_security.InvalidTokenError:
            return
        record = self._refresh_tokens.get_by_hash(jwt_security.hash_token(refresh_token))
        if record is not None:
            self._refresh_tokens.revoke(record.token_id)
        logger.info("auth.logout", user_id=payload.user_id)

    # ── Current user (from an access token) ──────────────────────────────

    def get_current_user(self, access_token: str) -> User:
        try:
            payload = jwt_security.decode_token(
                self._settings, access_token, expected_type=jwt_security.TokenType.ACCESS
            )
        except jwt_security.InvalidTokenError as exc:
            raise InvalidAccessTokenError() from exc
        record = self._users.get_by_id(payload.user_id)
        if record is None or not record.user.is_active:
            raise InvalidAccessTokenError()
        return record.user

    # ── Role management ──────────────────────────────────────────────────

    def set_role(self, user_id: str, role: UserRole) -> User:
        """
        Promote/demote a user's role.

        Raises:
            UserNotFoundError: If no user with this id is stored — the
                route layer (``app.api.v1.auth.routes``) translates this to
                a 404. Callers must independently enforce *who* is allowed
                to call this (see ``require_roles`` in
                ``app.api.dependencies.auth``) — this method itself performs
                no authorization check.
        """
        record = self._users.update_role(user_id, role)
        logger.info("auth.role_changed", user_id=user_id, new_role=role.value)
        return record.user
