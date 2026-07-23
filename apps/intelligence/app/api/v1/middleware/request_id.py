"""
RequestIDMiddleware — ensures every request has a request id.

If the caller supplies an ``X-Request-ID`` header, it is honoured
(propagated end-to-end, useful for distributed tracing); otherwise a new
one is generated. Every response carries the same id back in the
``X-Request-ID`` header, and route handlers can read it from
``request.state.request_id``.
"""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

REQUEST_ID_HEADER = "X-Request-ID"


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Attaches a request id to every request and echoes it on the response."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request_id = request.headers.get(REQUEST_ID_HEADER) or str(uuid.uuid4())
        request.state.request_id = request_id

        response = await call_next(request)
        response.headers[REQUEST_ID_HEADER] = request_id
        return response
