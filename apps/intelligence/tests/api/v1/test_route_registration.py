"""
Tests confirming every required v1 route is registered with the correct
HTTP method and appears in the generated OpenAPI schema.
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI

REQUIRED_ROUTES: list[tuple[str, str]] = [
    ("POST", "/api/v1/chat"),
    ("POST", "/api/v1/chat/stream"),
    ("POST", "/api/v1/questions"),
    ("POST", "/api/v1/cbt/generate"),
    ("POST", "/api/v1/revision"),
    ("POST", "/api/v1/lesson"),
    ("POST", "/api/v1/knowledge/upload"),
    ("POST", "/api/v1/knowledge/process"),
    ("GET", "/api/v1/knowledge"),
    ("GET", "/api/v1/knowledge/{id}"),
    ("POST", "/api/v1/search"),
    ("POST", "/api/v1/search/semantic"),
    ("POST", "/api/v1/evaluation"),
    ("GET", "/api/v1/admin/health"),
    ("GET", "/api/v1/admin/statistics"),
]


@pytest.fixture()
def app(client) -> FastAPI:  # type: ignore[no-untyped-def]
    return client.app


class TestRouteTable:
    @pytest.mark.parametrize(("method", "path"), REQUIRED_ROUTES)
    def test_route_is_registered(self, app: FastAPI, method: str, path: str) -> None:
        registered = {
            (route.path, m)
            for route in app.routes
            if hasattr(route, "methods") and hasattr(route, "path")
            for m in route.methods
        }
        assert (path, method) in registered

    def test_no_unexpected_v1_routes_are_missing(self, app: FastAPI) -> None:
        registered_v1 = {
            (m, route.path)
            for route in app.routes
            if hasattr(route, "methods") and hasattr(route, "path") and route.path.startswith("/api/v1")
            for m in route.methods
            if m != "HEAD"  # FastAPI auto-adds HEAD alongside GET
        }
        assert set(REQUIRED_ROUTES) <= registered_v1


class TestOpenApiSchema:
    def test_every_required_path_appears_in_the_schema(self, app: FastAPI) -> None:
        schema = app.openapi()
        schema_paths = schema["paths"]

        for method, path in REQUIRED_ROUTES:
            assert path in schema_paths, f"{path} missing from OpenAPI schema"
            assert method.lower() in schema_paths[path], f"{method} {path} missing from OpenAPI schema"

    def test_stub_routes_document_a_501_response(self, app: FastAPI) -> None:
        # /api/v1/chat is a real route now (see test_chat_endpoint.py) —
        # /chat/stream is still a genuine 501 stub.
        schema = app.openapi()
        operation = schema["paths"]["/api/v1/chat/stream"]["post"]

        assert "501" in operation["responses"]

    def test_health_route_does_not_document_a_501_response(self, app: FastAPI) -> None:
        schema = app.openapi()
        operation = schema["paths"]["/api/v1/admin/health"]["get"]

        assert "501" not in operation["responses"]

    def test_chat_tagged_correctly(self, app: FastAPI) -> None:
        schema = app.openapi()
        assert schema["paths"]["/api/v1/chat"]["post"]["tags"] == ["chat"]

    def test_admin_tagged_correctly(self, app: FastAPI) -> None:
        schema = app.openapi()
        assert schema["paths"]["/api/v1/admin/health"]["get"]["tags"] == ["admin"]
