"""
Request/response schemas for POST /auth/register, /login, /refresh,
/logout, GET /auth/me, and PATCH /auth/users/{id}/role.

``password`` is capped at 72 bytes on the way in — bcrypt (see
``app.auth.security.password``) silently truncates/rejects anything
longer, so the API contract makes that limit explicit rather than
surprising.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.auth.models.enums import UserRole

_MIN_PASSWORD_LENGTH = 8
_MAX_PASSWORD_LENGTH = 72


class RegisterRequest(BaseModel):
    email: str
    name: str = Field(..., min_length=1, max_length=200)
    password: str = Field(..., min_length=_MIN_PASSWORD_LENGTH, max_length=_MAX_PASSWORD_LENGTH)

    @field_validator("email")
    @classmethod
    def _validate_email_shape(cls, value: str) -> str:
        """
        Reject an obviously-malformed email at the request boundary (422,
        with a field-level error) rather than letting it reach
        ``app.auth.schemas.user.User``'s own validator, which would only
        surface as an opaque 500 — see ``app.core.errors`` for why
        unhandled exceptions never leak details to the caller.
        """
        normalized = value.strip().lower()
        local, _, domain = normalized.partition("@")
        if not local or "." not in domain or domain.startswith(".") or domain.endswith("."):
            raise ValueError("Not a valid email address.")
        return normalized


class LoginRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=1, max_length=_MAX_PASSWORD_LENGTH)


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: str


class RoleUpdateRequest(BaseModel):
    role: UserRole


class UserResponseData(BaseModel):
    """A user account — never includes the password hash."""

    id: str
    email: str
    name: str
    role: UserRole
    is_active: bool
    created_at: datetime
    updated_at: datetime


class TokenResponseData(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = Field(..., description="Seconds until the access token expires.")


class LoginResponseData(BaseModel):
    user: UserResponseData
    tokens: TokenResponseData


class MessageResponseData(BaseModel):
    message: str
