"""
Password hashing — ``bcrypt`` called directly (no passlib), to avoid the
passlib/bcrypt>=4 compatibility break that affects a large share of the
FastAPI ecosystem's tutorials as of late 2024/2025. bcrypt itself
truncates/rejects input over 72 bytes; ``RegisterRequest.password`` (see
``app.api.v1.schemas.auth``) caps input length before it ever reaches this
module, so that's never a surprise here.
"""

from __future__ import annotations

import bcrypt

_BCRYPT_ROUNDS = 12


def hash_password(plain_password: str) -> str:
    """Hash *plain_password*, returning a string safe to persist."""
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt(rounds=_BCRYPT_ROUNDS))
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """True if *plain_password* matches *hashed_password*."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except ValueError:
        # Malformed/foreign hash (e.g. a corrupted or non-bcrypt value) —
        # never a match, never a 500.
        return False
