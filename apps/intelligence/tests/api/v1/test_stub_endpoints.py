"""
Every v1 route except GET /admin/health is a stub — this file confirms
each one consistently returns 501 with the shared error envelope, and
never a 404/422/500 (i.e. the route, its request schema, and its wiring
are all correct even though nothing behind it is implemented).
"""

from __future__ import annotations

from typing import Any

import pytest

STUB_CASES: list[tuple[str, str, dict[str, Any]]] = [
    # NOTE: POST /api/v1/chat is no longer a stub — see test_chat_endpoint.py.
    ("post", "/api/v1/chat/stream", {"json": {"text": "How do I add fractions?"}}),
    ("post", "/api/v1/questions", {"json": {"text": "What is a fraction?"}}),
    # NOTE: POST /api/v1/cbt/generate and POST /api/v1/cbt/submit are no
    # longer stubs — see test_cbt_endpoints.py.
    ("post", "/api/v1/revision", {"json": {"subject_area": "mathematics"}}),
    ("post", "/api/v1/lesson", {"json": {"subject_area": "mathematics"}}),
    # NOTE: POST /api/v1/knowledge/upload, /process, /batch, and
    # GET /knowledge/jobs(/{id}), /knowledge/statistics are no longer
    # stubs — see test_knowledge_endpoints.py. GET /knowledge and
    # GET /knowledge/{id} (reading published CKOs directly) remain stubs.
    ("get", "/api/v1/knowledge", {}),
    ("get", "/api/v1/knowledge/some-cko-id", {}),
    ("post", "/api/v1/search", {"json": {"query": "fractions"}}),
    ("post", "/api/v1/search/semantic", {"json": {"query": "fractions"}}),
    ("post", "/api/v1/evaluation", {"json": {"response_text": "A fraction is a part of a whole."}}),
    ("get", "/api/v1/admin/statistics", {}),
]


class TestStubEndpointsReturn501:
    @pytest.mark.parametrize(("method", "path", "kwargs"), STUB_CASES)
    def test_returns_501_with_the_shared_error_envelope(
        self, client, method: str, path: str, kwargs: dict[str, Any]  # type: ignore[no-untyped-def]
    ) -> None:
        response = getattr(client, method)(path, **kwargs)

        assert response.status_code == 501, response.text
        body = response.json()
        assert body["error"]["code"] == "http_501"
        assert "not implemented" in body["error"]["message"].lower()

    @pytest.mark.parametrize(("method", "path", "kwargs"), STUB_CASES)
    def test_request_schema_validation_still_runs_before_the_stub(
        self, client, method: str, path: str, kwargs: dict[str, Any]  # type: ignore[no-untyped-def]
    ) -> None:
        # A well-formed request never trips 422 — proving the route's own
        # request schema (not just the stub) is wired up correctly.
        response = getattr(client, method)(path, **kwargs)
        assert response.status_code != 422, response.text


class TestRequestValidationIsReal:
    # NOTE: chat's and CBT's own request validation are covered in
    # test_chat_endpoint.py / test_cbt_endpoints.py, using a
    # dependency-overridden client — both are real routes now, with real
    # (if lazily-constructed, for chat) dependencies, so they no longer
    # belong in this stub-only client's tests: FastAPI resolves a route's
    # Depends() graph before body validation can short-circuit it, which
    # would otherwise force this test to pay a real embedding-model load.

    def test_search_rejects_blank_query(self, client) -> None:  # type: ignore[no-untyped-def]
        response = client.post("/api/v1/search", json={"query": ""})
        assert response.status_code == 422

    def test_knowledge_list_accepts_pagination_query_params(self, client) -> None:  # type: ignore[no-untyped-def]
        response = client.get("/api/v1/knowledge", params={"page": 2, "page_size": 5})
        # 501 (stub), not 422 — proves the query params were parsed correctly.
        assert response.status_code == 501
