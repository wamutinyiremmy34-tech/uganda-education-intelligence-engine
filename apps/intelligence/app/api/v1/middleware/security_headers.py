"""
SecurityHeadersMiddleware — adds standard, low-risk security response
headers to every response.

This service is a pure JSON API (no HTML rendered, no first-party
cookies), which makes the right defaults unusually simple and safe:
``default-src 'none'`` never breaks a JSON response, ``X-Frame-Options:
DENY`` can never break an endpoint nothing embeds in an iframe, and so on.
``/docs``/``/redoc`` (only ever mounted when ``settings.is_debug``, see
``app/main.py::create_app``) render actual HTML/JS from Swagger UI's own
CDN — the CSP below would break them, so it is skipped entirely for those
two paths rather than carved out with exceptions that would need to track
Swagger UI's exact asset origins.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

_DOCS_PATHS = {"/docs", "/redoc", "/openapi.json"}

_STATIC_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), interest-cohort=()",
}


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Adds `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, and a strict CSP."""

    def __init__(self, app: ASGIApp, *, hsts_enabled: bool) -> None:
        super().__init__(app)
        self._hsts_enabled = hsts_enabled

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response = await call_next(request)

        for header, value in _STATIC_HEADERS.items():
            response.headers.setdefault(header, value)

        if request.url.path not in _DOCS_PATHS:
            response.headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")

        if self._hsts_enabled:
            # Only meaningful (and only ever sent) once the deployment is
            # actually served over HTTPS — see ``hsts_enabled`` wiring in
            # ``app/main.py``, gated on ``settings.is_production``. Sending
            # this over plain HTTP is harmless (browsers ignore HSTS on
            # insecure origins) but including it in dev responses would be
            # noise, so it's opt-in.
            response.headers.setdefault("Strict-Transport-Security", "max-age=63072000; includeSubDomains")

        return response
