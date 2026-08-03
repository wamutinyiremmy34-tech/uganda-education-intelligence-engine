"""
Root-level pytest configuration.

Session-scoped environment defaults so the *entire* test suite — including
the large pre-existing suite that spins up ``TestClient(create_app())`` —
gets safe, deterministic settings for the subsystems added on top of the
existing codebase (database, JWT signing, rate limiting), without needing
to touch every individual test file. Mirrors ``.env.test.example``.

Uses ``os.environ.setdefault`` (real process env vars), not a ``.env``
file: pydantic-settings' own documented precedence
(``app/config/settings.py``) is real env vars > ``.env`` file > class
default, so this reliably wins over whatever a contributor's local
``apps/intelligence/.env`` happens to have, without needing to touch that
file (which may hold a real ``GEMMA_API_KEY`` a contributor doesn't want
overwritten) — while still respecting an explicit override if a real env
var is already exported before pytest runs (``setdefault`` never
clobbers one that's already set).
"""

from __future__ import annotations

import os

import pytest

from app.config.settings import get_settings


@pytest.fixture(autouse=True, scope="session")
def _test_environment_defaults() -> None:
    os.environ.setdefault("ENVIRONMENT", "test")
    os.environ.setdefault("LLM_PROVIDER", "gemma")
    os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
    os.environ.setdefault("SECRET_KEY", "test-secret-key-not-for-production-use-only")
    # Many existing endpoint tests make several sequential requests to the
    # same route (e.g. upload -> process -> list jobs) from the same
    # TestClient — without this, a strict RATE_LIMIT_AI/RATE_LIMIT_UPLOAD
    # could make an otherwise-correct test fail with 429, which is a rate
    # limiting concern, not a bug in whatever the test is actually
    # exercising. Rate limiting itself is covered directly by
    # tests/core/test_rate_limit.py instead.
    os.environ.setdefault("RATE_LIMIT_ENABLED", "false")
    get_settings.cache_clear()
