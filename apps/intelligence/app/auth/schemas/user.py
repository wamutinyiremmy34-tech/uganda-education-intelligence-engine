"""
User — the public domain model for an authenticated account. Never carries
the password hash (see ``UserRecord``, the internal repository return type
that does — mirrors ``app.knowledge.repository.models.models.CKORecord``
wrapping a bare domain object with storage-only bookkeeping).

Deliberately does not use Pydantic's ``EmailStr`` (which requires the
``email-validator`` package) to avoid adding a dependency for a single
field — ``_normalize_email`` below does the same "looks like an email,
lower-cased" check this service actually needs.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, field_validator

from app.auth.models.enums import UserRole


class User(BaseModel):
    id: str
    email: str
    name: str
    role: UserRole
    is_active: bool
    created_at: datetime
    updated_at: datetime

    @field_validator("email")
    @classmethod
    def _normalize_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        local, _, domain = normalized.partition("@")
        if not local or "." not in domain or domain.startswith(".") or domain.endswith("."):
            raise ValueError("Not a valid email address.")
        return normalized


class UserRecord(BaseModel):
    """Internal repository return type: a ``User`` plus its hashed password — never sent to a client."""

    user: User
    hashed_password: str
