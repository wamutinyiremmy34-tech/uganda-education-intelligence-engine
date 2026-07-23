"""
RequestTimingMiddleware — measures wall-clock request processing time.

Exposes the elapsed time (in milliseconds) via the ``X-Process-Time-Ms``
response header. Pure instrumentation — no business logic.
"""

from __future__ import annotations

import time
from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

TIMING_HEADER = "X-Process-Time-Ms"


class RequestTimingMiddleware(BaseHTTPMiddleware):
    """Adds an ``X-Process-Time-Ms`` header reporting request duration."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000
        response.headers[TIMING_HEADER] = f"{elapsed_ms:.2f}"
        return response
