"""
Rate limiting — a shared ``slowapi`` ``Limiter``, keyed by client IP
(``get_remote_address``), with named limit tiers pulled from ``Settings``
so operators can retune them via an env var, without a code change.

Applied selectively per-route (not globally) via ``@limiter.limit(...)``
decorators on the routes that most need it — see
``app.api.v1.auth.routes`` (login/register/refresh), ``app.api.v1.chat.
routes`` (the LLM-backed tutor/CBT endpoints), ``app.api.v1.search.
routes``, ``app.api.v1.knowledge.routes`` (upload), and
``app.api.v1.admin.routes`` — rather than one blanket limit for every
route, since the right ceiling for a login attempt is very different from
the right ceiling for a health check.

``slowapi`` is an in-memory limiter by default (per process). That's a
known, disclosed limitation under multiple uvicorn workers — see the
Rate Limiting section of ``apps/intelligence/README.md``'s "Running in
production" notes: each worker enforces its own independent counters, so
the *effective* ceiling under N workers is roughly N times the configured
number. Acceptable for this milestone (mirrors the existing
``InMemoryCBTRepository``/acquisition-job precedent of "correct within a
process, revisit if true multi-worker horizontal state sharing is
needed" — a Redis-backed slowapi storage backend is a drop-in upgrade
later without changing any call site).
"""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.config.settings import get_settings
from app.core.errors import ErrorDetail, ErrorResponse
from app.utils.logging import get_logger

logger = get_logger(__name__)

limiter = Limiter(key_func=get_remote_address)


def configure_limiter(*, enabled: bool) -> None:
    """Toggle the limiter on/off per ``Settings.RATE_LIMIT_ENABLED`` — called once from ``app.main``."""
    limiter.enabled = enabled


# ── Dynamic limit strings ──────────────────────────────────────────────────
#
# Callables (not plain strings) so a limit change via env var takes effect
# without a restart-free reload being required beyond the usual
# ``get_settings`` cache — slowapi calls these once per matching request.


def auth_limit() -> str:
    return get_settings().RATE_LIMIT_AUTH


def ai_limit() -> str:
    return get_settings().RATE_LIMIT_AI


def upload_limit() -> str:
    return get_settings().RATE_LIMIT_UPLOAD


def import_limit() -> str:
    return get_settings().RATE_LIMIT_IMPORT


def default_limit() -> str:
    return get_settings().RATE_LIMIT_DEFAULT


async def rate_limit_exceeded_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Translate slowapi's ``RateLimitExceeded`` into the same JSON error
    envelope every other error in this service uses (see
    ``app.core.errors``) — a caller should never see a different response
    shape just because the failure was a 429 instead of a 404/500.
    """
    assert isinstance(exc, RateLimitExceeded)  # noqa: S101 - narrows for mypy; FastAPI only calls this for RateLimitExceeded
    logger.warning(
        "http.rate_limit_exceeded",
        path=request.url.path,
        method=request.method,
        limit=str(exc.detail),
    )
    payload = ErrorResponse(
        error=ErrorDetail(
            code="rate_limit_exceeded",
            message="Too many requests. Please try again later.",
            details=str(exc.detail),
        )
    )
    response = JSONResponse(status_code=429, content=payload.model_dump(mode="json"))
    # slowapi's own ``SlowAPIMiddleware`` sets a precise ``Retry-After`` when
    # a limiter-tracked response passes back through it; this handler runs
    # first (exception handlers take priority over middleware for the
    # response that actually reaches the client), so a conservative flat
    # fallback is used here rather than reaching into slowapi's internals.
    response.headers.setdefault("Retry-After", "60")
    return response
