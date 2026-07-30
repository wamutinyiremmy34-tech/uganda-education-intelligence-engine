"""
JWT creation/verification for access and refresh tokens.

Access tokens are short-lived and stateless (verified by signature +
expiry alone). Refresh tokens are also JWTs (so verification code is
shared) but are additionally tracked server-side by the SHA-256 hash of
the encoded token — never the raw token — in ``refresh_tokens`` (see
``app.auth.repository``), so a single refresh token can be revoked
(logout) or rotated-out-on-use without waiting for its natural expiry. See
``app.auth.services.auth_service.AuthService`` for how the two are tied
together.
"""

from __future__ import annotations

import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum

import jwt

from app.auth.models.enums import UserRole
from app.config.settings import Settings

# Process-lifetime fallback signing key, used only when ``Settings.SECRET_KEY``
# is empty (development/test convenience, mirroring the existing Gemma
# "placeholder mode" precedent). Regenerated on every process start, so
# every token it signs is invalidated on restart — acceptable for local
# dev, rejected outright in production by
# ``Settings.validate_for_production()``.
_fallback_secret_key = secrets.token_urlsafe(48)


class TokenType(StrEnum):
    ACCESS = "access"
    REFRESH = "refresh"


@dataclass(frozen=True)
class TokenPayload:
    user_id: str
    role: UserRole
    token_type: TokenType
    jti: str
    expires_at: datetime


class InvalidTokenError(Exception):
    """Raised for any token that fails to decode, verify, has expired, or has the wrong type."""


def _signing_key(settings: Settings) -> str:
    return settings.SECRET_KEY or _fallback_secret_key


def hash_token(raw_token: str) -> str:
    """SHA-256 hash of an encoded token, for server-side storage/lookup — the raw token itself is never persisted."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_access_token(settings: Settings, *, user_id: str, role: UserRole) -> str:
    """Issue a short-lived access token — ``Settings.ACCESS_TOKEN_EXPIRE_MINUTES``."""
    return _encode(
        settings,
        user_id=user_id,
        role=role,
        token_type=TokenType.ACCESS,
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )


def create_refresh_token(settings: Settings, *, user_id: str, role: UserRole) -> tuple[str, str, datetime]:
    """
    Issue a new refresh token.

    Returns ``(raw_token, jti, expires_at)`` — the caller
    (``AuthService.issue_tokens``) persists ``hash_token(raw_token)``
    (never the raw token) alongside ``jti``/``expires_at`` via
    ``BaseRefreshTokenRepository.create()``, and returns only ``raw_token``
    to the client.
    """
    expires_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    jti = str(uuid.uuid4())
    token = _encode(
        settings, user_id=user_id, role=role, token_type=TokenType.REFRESH, expires_delta=expires_delta, jti=jti
    )
    expires_at = datetime.now(tz=UTC) + expires_delta
    return token, jti, expires_at


def decode_token(settings: Settings, token: str, *, expected_type: TokenType) -> TokenPayload:
    """
    Decode and verify *token*'s signature, expiry, and type.

    Raises ``InvalidTokenError`` for anything wrong — malformed, expired,
    wrong signature, or the wrong ``token_type`` (e.g. an access token
    presented where a refresh token is required) — a single error type so
    callers never need to distinguish *why* a token was rejected (that
    distinction is exactly the kind of detail that should never reach an
    API consumer — see ``app.core.errors``' rationale for the same
    principle applied to every other error in this service).
    """
    try:
        claims = jwt.decode(token, _signing_key(settings), algorithms=[settings.JWT_ALGORITHM])
    except jwt.PyJWTError as exc:
        raise InvalidTokenError(str(exc)) from exc

    token_type = claims.get("type")
    if token_type != expected_type.value:
        raise InvalidTokenError(f"Expected a {expected_type.value} token, got '{token_type}'.")

    try:
        return TokenPayload(
            user_id=claims["sub"],
            role=UserRole(claims["role"]),
            token_type=TokenType(token_type),
            jti=claims["jti"],
            expires_at=datetime.fromtimestamp(claims["exp"], tz=UTC),
        )
    except (KeyError, ValueError) as exc:
        raise InvalidTokenError(f"Malformed token claims: {exc}") from exc


def _encode(
    settings: Settings,
    *,
    user_id: str,
    role: UserRole,
    token_type: TokenType,
    expires_delta: timedelta,
    jti: str | None = None,
) -> str:
    now = datetime.now(tz=UTC)
    claims = {
        "sub": user_id,
        "role": role.value,
        "type": token_type.value,
        "jti": jti or str(uuid.uuid4()),
        "iat": now,
        "exp": now + expires_delta,
    }
    return jwt.encode(claims, _signing_key(settings), algorithm=settings.JWT_ALGORITHM)
