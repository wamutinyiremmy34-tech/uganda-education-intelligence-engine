"""
Global exception handling — a single, consistent JSON error envelope for
every error response the API returns.

Every error — a 404 for an unmatched route, a 422 validation failure, an
explicit ``HTTPException`` raised by a route, or an unexpected unhandled
exception — is rendered as:

    {
      "error": {
        "code": "validation_error",
        "message": "Request validation failed.",
        "details": [...]            // optional, shape depends on "code"
      }
    }

Rationale
---------
Without this, FastAPI's defaults produce three different shapes depending on
what went wrong (``{"detail": "..."}`` for HTTP/validation errors, an
unhandled traceback for anything else). A single envelope means every API
consumer — the web app, tests, or a future mobile client — can parse errors
the same way regardless of which layer raised them.

Unhandled exceptions are logged with the full traceback via structlog but
never leak their message to the client — only a generic, safe message is
returned, to avoid exposing internals (stack traces, file paths, query
fragments) to callers.
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, status
from fastapi.exceptions import RequestValidationError
from fastapi.requests import Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.utils.logging import get_logger

logger = get_logger(__name__)


class ErrorDetail(BaseModel):
    """The body of every error envelope's ``"error"`` key."""

    code: str
    message: str
    details: Any = None


class ErrorResponse(BaseModel):
    """The full JSON shape returned for every error response."""

    error: ErrorDetail


def _error_response(status_code: int, code: str, message: str, details: Any = None) -> JSONResponse:
    payload = ErrorResponse(error=ErrorDetail(code=code, message=message, details=details))
    return JSONResponse(status_code=status_code, content=payload.model_dump(mode="json"))


# ── Handlers ────────────────────────────────────────────────────────────────


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """
    Handle FastAPI/Pydantic request validation failures (422).

    ``exc.errors()`` is Pydantic's structured error list (field location,
    message, error type) — returned verbatim under ``details`` so callers can
    build field-level UI feedback without re-parsing a plain-text message.

    The ``ctx`` sub-dict may contain raw exception objects (e.g. the
    ``ValueError`` raised by a ``@field_validator``) which Pydantic cannot
    JSON-serialize when ``model_dump(mode='json')`` is called later.  We
    convert any non-serializable value in ``ctx`` to its string representation
    so the error envelope is always valid JSON.
    """
    raw_errors = exc.errors()
    safe_errors = []
    for error in raw_errors:
        if "ctx" in error:
            safe_ctx = {
                k: str(v) if not isinstance(v, (str, int, float, bool, type(None))) else v
                for k, v in error["ctx"].items()
            }
            error = {**error, "ctx": safe_ctx}
        safe_errors.append(error)

    logger.warning(
        "http.validation_error",
        path=request.url.path,
        method=request.method,
        errors=safe_errors,
    )
    return _error_response(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        code="validation_error",
        message="Request validation failed.",
        details=safe_errors,
    )


async def http_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    """
    Handle explicit ``HTTPException``s and framework-raised HTTP errors
    (e.g. 404 for an unmatched route, 405 for a disallowed method).

    The original status code is always preserved; only the response body
    shape changes to match the shared envelope.
    """
    log = logger.warning if exc.status_code < 500 else logger.error
    log(
        "http.exception",
        path=request.url.path,
        method=request.method,
        status_code=exc.status_code,
        detail=exc.detail,
    )
    return _error_response(
        status_code=exc.status_code,
        code=f"http_{exc.status_code}",
        message=str(exc.detail),
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Last-resort handler for any exception not caught anywhere else.

    Logs the full exception (with traceback, via ``exc_info=True``) for
    operators, but returns only a generic message to the caller — the
    exception's own message may contain internal details that should never
    reach an API consumer.
    """
    logger.error(
        "http.unhandled_exception",
        path=request.url.path,
        method=request.method,
        exception_type=type(exc).__name__,
        exc_info=True,
    )
    return _error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        code="internal_server_error",
        message="An unexpected error occurred. Please try again later.",
    )


def register_exception_handlers(app: FastAPI) -> None:
    """
    Register all global exception handlers on *app*.

    Call once from the application factory (``app/main.py``), before the app
    starts serving requests. Order does not matter — FastAPI dispatches by
    exception type/specificity, not registration order.
    """
    # Starlette's typeshed stubs type add_exception_handler's callback as
    # Callable[[Request, Exception], ...] regardless of the registered
    # exception class, so mypy sees our more specific handler signatures
    # (RequestValidationError / StarletteHTTPException) as incompatible even
    # though this is exactly FastAPI's own documented pattern.
    app.add_exception_handler(RequestValidationError, validation_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, unhandled_exception_handler)
