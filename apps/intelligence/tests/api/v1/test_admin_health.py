"""
Tests for the one genuinely working v1 route: GET /api/v1/admin/health.
"""

from __future__ import annotations


class TestAdminHealth:
    def test_returns_200_with_the_success_envelope(self, client) -> None:  # type: ignore[no-untyped-def]
        response = client.get("/api/v1/admin/health")

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["data"]["status"] == "healthy"

    def test_reports_version_and_environment(self, client) -> None:  # type: ignore[no-untyped-def]
        response = client.get("/api/v1/admin/health")

        data = response.json()["data"]
        assert data["version"]
        assert data["environment"] in {"development", "staging", "production", "test"}

    def test_does_not_require_a_request_body(self, client) -> None:  # type: ignore[no-untyped-def]
        response = client.get("/api/v1/admin/health")
        assert response.status_code == 200

    def test_is_distinct_from_the_root_health_endpoint(self, client) -> None:  # type: ignore[no-untyped-def]
        v1_response = client.get("/api/v1/admin/health")
        root_response = client.get("/health")

        assert v1_response.status_code == 200
        assert root_response.status_code == 200
        # v1's payload is a subset shape (no llm_provider field) — confirms
        # it is genuinely a separate, minimal endpoint, not an alias.
        assert "llm_provider" not in v1_response.json()["data"]
        assert "llm_provider" in root_response.json()
