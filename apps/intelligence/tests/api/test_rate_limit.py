"""
Tests for app.core.rate_limit.

The dynamic limit functions and ``configure_limiter`` are tested directly;
end-to-end 429 behaviour is tested against a minimal app (not the full
``create_app()``) both to keep this fast and because the full app's own
test suite runs with ``RATE_LIMIT_ENABLED=false`` (see tests/conftest.py)
specifically so rate limiting can't make unrelated endpoint tests flaky.
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from slowapi.middleware import SlowAPIMiddleware
from slowapi.errors import RateLimitExceeded

from app.config.settings import get_settings
from app.core.rate_limit import (
    ai_limit,
    auth_limit,
    configure_limiter,
    default_limit,
    limiter,
    rate_limit_exceeded_handler,
    upload_limit,
)


class TestConfigureLimiter:
    def test_enabled_true_sets_limiter_enabled(self) -> None:
        configure_limiter(enabled=True)
        assert limiter.enabled is True

    def test_enabled_false_disables_the_limiter(self) -> None:
        configure_limiter(enabled=False)
        assert limiter.enabled is False
        configure_limiter(enabled=True)  # restore for any test that runs after this one


class TestDynamicLimitStrings:
    def test_each_limit_reads_from_current_settings(self) -> None:
        get_settings.cache_clear()
        assert auth_limit() == get_settings().RATE_LIMIT_AUTH
        assert ai_limit() == get_settings().RATE_LIMIT_AI
        assert upload_limit() == get_settings().RATE_LIMIT_UPLOAD
        assert default_limit() == get_settings().RATE_LIMIT_DEFAULT
        get_settings.cache_clear()


def _minimal_rate_limited_app() -> FastAPI:
    app = FastAPI()
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)  # type: ignore[arg-type]
    app.add_middleware(SlowAPIMiddleware)

    @app.get("/limited")
    @limiter.limit("2/minute")
    async def limited(request: Request) -> dict[str, bool]:
        return {"ok": True}

    return app


class TestRateLimitExceededHandler:
    def test_exceeding_the_limit_returns_429_with_the_shared_error_envelope(self) -> None:
        configure_limiter(enabled=True)
        app = _minimal_rate_limited_app()
        client = TestClient(app)

        client.get("/limited")
        client.get("/limited")
        response = client.get("/limited")

        assert response.status_code == 429
        body = response.json()
        assert body["error"]["code"] == "rate_limit_exceeded"
        assert "Retry-After" in response.headers

    def test_disabled_limiter_never_returns_429(self) -> None:
        configure_limiter(enabled=False)
        app = _minimal_rate_limited_app()
        client = TestClient(app)

        for _ in range(5):
            response = client.get("/limited")
            assert response.status_code == 200

        configure_limiter(enabled=True)  # restore
