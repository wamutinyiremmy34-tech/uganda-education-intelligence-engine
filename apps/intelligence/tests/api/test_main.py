"""
Tests for app.main — the FastAPI app factory, lifespan, and the / and
/health routes.

Uses FastAPI's TestClient as a context manager so the lifespan (LLM
provider construction + initialisation) actually runs, exercising the same
startup path used in production.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.config.settings import get_settings
from app.main import create_app


@pytest.fixture()
def client() -> Iterator[TestClient]:
    get_settings.cache_clear()
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client
    get_settings.cache_clear()


class TestAppFactory:
    def test_create_app_returns_a_fresh_instance_each_call(self) -> None:
        get_settings.cache_clear()
        app_one = create_app()
        app_two = create_app()
        assert app_one is not app_two

    def test_debug_mode_exposes_docs(self) -> None:
        get_settings.cache_clear()
        app = create_app()
        settings = get_settings()
        if settings.is_debug:
            assert app.docs_url == "/docs"
        else:
            assert app.docs_url is None


class TestRootEndpoint:
    def test_returns_service_identity(self, client: TestClient) -> None:
        response = client.get("/")

        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "running"
        assert isinstance(body["name"], str) and body["name"]
        assert isinstance(body["version"], str) and body["version"]


class TestHealthEndpoint:
    def test_returns_llm_health_status(self, client: TestClient) -> None:
        response = client.get("/health")

        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "healthy"
        assert body["llm_provider"] == "gemma"
        assert isinstance(body["llm_healthy"], bool)
        assert "environment" in body
        assert "version" in body


class TestUnmatchedRoute:
    def test_404_uses_the_shared_error_envelope(self, client: TestClient) -> None:
        response = client.get("/this-route-does-not-exist")

        assert response.status_code == 404
        body = response.json()
        assert "error" in body
        assert body["error"]["code"] == "http_404"
        assert isinstance(body["error"]["message"], str) and body["error"]["message"]


class TestDisallowedMethod:
    def test_405_uses_the_shared_error_envelope(self, client: TestClient) -> None:
        response = client.post("/health")

        assert response.status_code == 405
        body = response.json()
        assert body["error"]["code"] == "http_405"
