"""
ExceptionMiddleware — a defense-in-depth safety net for unhandled
exceptions raised anywhere in the ASGI middleware stack.

``app.core.errors.register_exception_handlers`` already handles every
exception a route handler can raise (validation errors, explicit
``HTTPException``s, and anything unexpected) — see that module. This
middleware exists for the narrower case those handlers cannot cover:
FastAPI's exception-handler mechanism only wraps the routing/endpoint
layer, not other ASGI middleware sitting outside it (e.g. if
``RequestIDMiddleware`` or ``RequestTimingMiddleware`` themselves raised).
Without this, such an exception would propagate all the way to the ASGI
server as a raw 500 with no consistent body.

The response shape intentionally matches ``app.core.errors.ErrorResponse``
exactly, so a caller can never observe two different error shapes
depending on which layer happened to fail.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.errors import ErrorDetail, ErrorResponse
from app.utils.logging import get_logger

logger = get_logger(__name__)


class ExceptionMiddleware(BaseHTTPMiddleware):
    """Catches any exception that escapes the rest of the middleware stack."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        try:
            return await call_next(request)
        except Exception as exc:  # noqa: BLE001 - intentional last-resort catch-all
            logger.error(
                "api.middleware.unhandled_exception",
                path=request.url.path,
                method=request.method,
                exception_type=type(exc).__name__,
                exc_info=True,
            )
            payload = ErrorResponse(
                error=ErrorDetail(
                    code="internal_server_error",
                    message="An unexpected error occurred. Please try again later.",
                )
            )
            return JSONResponse(status_code=500, content=payload.model_dump(mode="json"))
