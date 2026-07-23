"""
Tests for the three v1 middlewares: RequestIDMiddleware,
RequestTimingMiddleware, ExceptionMiddleware.

Each middleware is also tested in isolation against a minimal FastAPI app
(rather than only the full app) so its behaviour is verified independently
of app.core.errors' own exception handlers — this matters most for
ExceptionMiddleware, whose whole purpose is to catch what those handlers
structurally cannot (see the package README, §5).
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.requests import Request

from app.api.v1.middleware.exception import ExceptionMiddleware
from app.api.v1.middleware.request_id import REQUEST_ID_HEADER, RequestIDMiddleware
from app.api.v1.middleware.timing import TIMING_HEADER, RequestTimingMiddleware


def _minimal_app(*middleware_classes: type) -> FastAPI:
    app = FastAPI()
    for middleware_cls in middleware_classes:
        app.add_middleware(middleware_cls)

    @app.get("/ok")
    async def ok() -> dict[str, bool]:
        return {"ok": True}

    @app.get("/boom")
    async def boom() -> dict[str, bool]:
        raise RuntimeError("kaboom — this should never reach the client")

    return app


class TestRequestIDMiddleware:
    def test_generates_a_request_id_when_none_supplied(self) -> None:
        app = _minimal_app(RequestIDMiddleware)
        client = TestClient(app)

        response = client.get("/ok")

        assert REQUEST_ID_HEADER.lower() in {h.lower() for h in response.headers}
        assert response.headers[REQUEST_ID_HEADER]

    def test_echoes_a_caller_supplied_request_id(self) -> None:
        app = _minimal_app(RequestIDMiddleware)
        client = TestClient(app)

        response = client.get("/ok", headers={REQUEST_ID_HEADER: "caller-supplied-id"})

        assert response.headers[REQUEST_ID_HEADER] == "caller-supplied-id"

    def test_two_requests_without_a_supplied_id_get_different_ids(self) -> None:
        app = _minimal_app(RequestIDMiddleware)
        client = TestClient(app)

        first = client.get("/ok").headers[REQUEST_ID_HEADER]
        second = client.get("/ok").headers[REQUEST_ID_HEADER]

        assert first != second

    def test_request_state_carries_the_id(self) -> None:
        captured: dict[str, str] = {}
        app = FastAPI()
        app.add_middleware(RequestIDMiddleware)

        @app.get("/inspect")
        async def inspect(request: Request) -> dict[str, str]:
            captured["request_id"] = request.state.request_id
            return {"ok": "true"}

        client = TestClient(app)
        response = client.get("/inspect", headers={REQUEST_ID_HEADER: "state-check-id"})

        assert response.status_code == 200
        assert captured["request_id"] == "state-check-id"


class TestRequestTimingMiddleware:
    def test_adds_a_numeric_timing_header(self) -> None:
        app = _minimal_app(RequestTimingMiddleware)
        client = TestClient(app)

        response = client.get("/ok")

        assert TIMING_HEADER in response.headers
        assert float(response.headers[TIMING_HEADER]) >= 0.0


class TestExceptionMiddleware:
    def test_catches_an_exception_and_returns_a_consistent_500(self) -> None:
        app = _minimal_app(ExceptionMiddleware)
        client = TestClient(app, raise_server_exceptions=False)

        response = client.get("/boom")

        assert response.status_code == 500
        body = response.json()
        assert body["error"]["code"] == "internal_server_error"
        assert "kaboom" not in body["error"]["message"]

    def test_normal_requests_pass_through_unaffected(self) -> None:
        app = _minimal_app(ExceptionMiddleware)
        client = TestClient(app)

        response = client.get("/ok")

        assert response.status_code == 200
        assert response.json() == {"ok": True}


class TestMiddlewareStackOnTheRealApp:
    """Confirms all three middlewares are actually mounted and effective end-to-end."""

    def test_headers_present_on_a_successful_response(self, client) -> None:  # type: ignore[no-untyped-def]
        response = client.get("/api/v1/admin/health")

        assert response.status_code == 200
        assert REQUEST_ID_HEADER.lower() in {h.lower() for h in response.headers}
        assert TIMING_HEADER in response.headers

    def test_headers_present_on_a_stub_501_response(self, client) -> None:  # type: ignore[no-untyped-def]
        # /api/v1/chat is a real route now (see test_chat_endpoint.py) — use
        # /chat/stream, still a genuine 501 stub, to exercise this middleware
        # behaviour without the real route's (lazily-constructed) dependencies.
        response = client.post("/api/v1/chat/stream", json={"text": "hi"})

        assert response.status_code == 501
        assert REQUEST_ID_HEADER.lower() in {h.lower() for h in response.headers}
        assert TIMING_HEADER in response.headers

    def test_headers_present_on_a_404_for_an_unmatched_route(self, client) -> None:  # type: ignore[no-untyped-def]
        response = client.get("/api/v1/this-route-does-not-exist")

        assert response.status_code == 404
        assert REQUEST_ID_HEADER.lower() in {h.lower() for h in response.headers}
