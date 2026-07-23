"""
Unit tests for app.core.errors — global exception handlers and the shared
error envelope.

Exercised directly against the handler functions (rather than only through
real routes) because the two existing routes take no parameters and cannot
naturally trigger a validation error — this keeps the test focused on the
error-handling contract itself without adding new API surface.
"""

from __future__ import annotations

import json

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.requests import Request

from app.core.errors import (
    http_exception_handler,
    register_exception_handlers,
    unhandled_exception_handler,
    validation_exception_handler,
)


def _make_request(path: str = "/test") -> Request:
    scope = {
        "type": "http",
        "method": "GET",
        "path": path,
        "raw_path": path.encode(),
        "root_path": "",
        "scheme": "http",
        "query_string": b"",
        "headers": [],
        "client": ("testclient", 123),
        "server": ("testserver", 80),
    }
    return Request(scope)


def _body(response) -> dict:  # type: ignore[no-untyped-def]
    return json.loads(bytes(response.body))


class TestValidationExceptionHandler:
    async def test_returns_422_with_error_envelope(self) -> None:
        request = _make_request()
        exc = RequestValidationError(
            errors=[{"loc": ("query", "grade"), "msg": "field required", "type": "missing"}]
        )

        response = await validation_exception_handler(request, exc)

        assert response.status_code == 422
        body = _body(response)
        assert body["error"]["code"] == "validation_error"
        assert body["error"]["details"][0]["msg"] == "field required"


class TestHttpExceptionHandler:
    async def test_preserves_status_code_and_detail(self) -> None:
        request = _make_request()
        exc = StarletteHTTPException(status_code=404, detail="Not Found")

        response = await http_exception_handler(request, exc)

        assert response.status_code == 404
        body = _body(response)
        assert body["error"]["code"] == "http_404"
        assert body["error"]["message"] == "Not Found"

    async def test_server_error_status_codes_are_preserved_too(self) -> None:
        request = _make_request()
        exc = StarletteHTTPException(status_code=503, detail="Service Unavailable")

        response = await http_exception_handler(request, exc)

        assert response.status_code == 503
        assert _body(response)["error"]["code"] == "http_503"


class TestUnhandledExceptionHandler:
    async def test_returns_500_without_leaking_the_exception_message(self) -> None:
        request = _make_request()
        exc = RuntimeError("a secret internal detail that must not leak")

        response = await unhandled_exception_handler(request, exc)

        assert response.status_code == 500
        body = _body(response)
        assert body["error"]["code"] == "internal_server_error"
        assert "secret internal detail" not in body["error"]["message"]


class TestRegisterExceptionHandlers:
    def test_registers_handlers_for_all_three_exception_types(self) -> None:
        app = FastAPI()
        register_exception_handlers(app)

        assert RequestValidationError in app.exception_handlers
        assert StarletteHTTPException in app.exception_handlers
        assert Exception in app.exception_handlers
