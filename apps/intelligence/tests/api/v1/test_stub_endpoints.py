"""
Tests for stub and auth-gated v1 routes.

``STUB_CASES`` covers every route that should return 501 when called by an
unauthenticated user with a well-formed request.

``AUTH_GATED_CASES`` covers routes that are auth-gated *and* still stubs:
an unauthenticated request correctly returns 403 (auth gate fires first),
not 501. This distinguishes "correctly gated stub" from a broken route.

NOTE: POST /api/v1/chat is no longer a stub — see test_chat_endpoint.py.
NOTE: POST /api/v1/cbt/generate and POST /api/v1/cbt/submit are no longer
stubs — see test_cbt_endpoints.py.
NOTE: POST /api/v1/search/semantic is no longer a stub — it is a real
endpoint backed by RetrievalService. Its dedicated tests live in
test_search_endpoints.py (or are covered by its dependency-override
client).
NOTE: GET /api/v1/knowledge and GET /api/v1/knowledge/{id} are no longer
stubs — they're real, super_administrator-gated Knowledge Management
Dashboard routes now (see app/api/v1/knowledge/routes.py's module
docstring for why they're gated rather than public). Their dedicated
tests live in test_knowledge_management_endpoints.py; this file only
covers their unauthenticated-request behaviour, in ``AUTH_GATED_REAL_CASES``
below.
"""

from __future__ import annotations

from typing import Any

import pytest

STUB_CASES: list[tuple[str, str, dict[str, Any]]] = [
    ("post", "/api/v1/chat/stream", {"json": {"text": "How do I add fractions?"}}),
    # NOTE: POST /api/v1/questions and POST /api/v1/revision are no longer
    # stubs — see test_questions_revision_endpoints.py.
    # NOTE: POST /api/v1/cbt/generate and POST /api/v1/cbt/submit are no
    # longer stubs — see test_cbt_endpoints.py.
    ("post", "/api/v1/search", {"json": {"query": "fractions"}}),
    ("post", "/api/v1/evaluation", {"json": {"response_text": "A fraction is a part of a whole."}}),
    ("post", "/api/v1/lesson", {"json": {"subject_area": "mathematics"}}),
]

# Routes that are auth-gated AND still stubs: an unauthenticated call
# correctly returns 401 (the auth dependency fires before the stub
# handler runs). This is the correct, intended behaviour.
AUTH_GATED_STUB_CASES: list[tuple[str, str, dict[str, Any]]] = [
    ("get", "/api/v1/admin/statistics", {}),
]

# Routes that are auth-gated and REAL (not stubs) — only their
# unauthenticated-request behaviour (401, shared error envelope) belongs in
# this stub-focused file; their actual business logic is covered by
# test_knowledge_management_endpoints.py's dependency-overridden client.
AUTH_GATED_REAL_CASES: list[tuple[str, str, dict[str, Any]]] = [
    ("get", "/api/v1/knowledge", {}),
    ("get", "/api/v1/knowledge/some-cko-id", {}),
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


class TestAuthGatedStubEndpoints:
    """
    Auth-gated stubs: an unauthenticated request returns 401 (not 501 and
    not 404/422/500). The gate is real; the stub is behind it.

    RFC 6750 / HTTP semantics: 401 means "no credentials supplied — please
    authenticate", 403 means "credentials valid but access denied".
    A request with no Authorization header must receive 401, not 403.
    """

    @pytest.mark.parametrize(("method", "path", "kwargs"), AUTH_GATED_STUB_CASES)
    def test_unauthenticated_request_returns_401(
        self, client, method: str, path: str, kwargs: dict[str, Any]  # type: ignore[no-untyped-def]
    ) -> None:
        response = getattr(client, method)(path, **kwargs)
        assert response.status_code == 401, response.text
        assert response.json()["error"]["code"] == "http_401"


class TestAuthGatedRealEndpoints:
    """Real (non-stub) routes gated to super_administrator: unauthenticated calls still get a clean 401."""

    @pytest.mark.parametrize(("method", "path", "kwargs"), AUTH_GATED_REAL_CASES)
    def test_unauthenticated_request_returns_401(
        self, client, method: str, path: str, kwargs: dict[str, Any]  # type: ignore[no-untyped-def]
    ) -> None:
        response = getattr(client, method)(path, **kwargs)
        assert response.status_code == 401, response.text
        assert response.json()["error"]["code"] == "http_401"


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

    def test_knowledge_list_pagination_query_params_do_not_trip_422(self, client) -> None:  # type: ignore[no-untyped-def]
        response = client.get("/api/v1/knowledge", params={"page": 2, "page_size": 5})
        # 401 (unauthenticated — this route is now real and super_admin-gated),
        # not 422 — proves the query params themselves parsed correctly and
        # the auth dependency, not query validation, is what's firing here.
        assert response.status_code == 401
