"""
Tests for the real POST /api/v1/chat endpoint.

Overrides ``get_tutor_service`` via FastAPI's ``app.dependency_overrides``
to inject a ``TutorService`` built from fast test doubles (a real
``AIOrchestrator`` — cheap, deterministic, no I/O — plus the same
``FakeRetrievalProvider``/``FakeLLM`` doubles the Tutor Skill's own test
suite uses) rather than the real embedding model / ChromaDB / live Gemma
Cloud call. This is the standard FastAPI testing pattern and keeps this
test fast without touching the lazy-singleton production dependencies in
``app.api.dependencies.tutor``.
"""

from __future__ import annotations

import json
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.ai.orchestrator.orchestrator import AIOrchestrator
from app.ai.skills.tutor.services.tutor_service import TutorService
from app.api.dependencies.tutor import get_tutor_service
from app.config.settings import get_settings
from app.main import create_app
from tests.ai.skills.tutor.conftest import FakeLLM, FakeRetrievalProvider

_STRUCTURED_RESPONSE = json.dumps(
    {
        "answer": "Photosynthesis is how plants make food using sunlight.",
        "key_points": ["Uses sunlight", "Produces glucose and oxygen"],
        "examples": ["A green leaf absorbing sunlight"],
        "practice_questions": ["What gas do plants release during photosynthesis?"],
        "learning_outcomes": ["Explain the process of photosynthesis"],
    }
)


@pytest.fixture()
def fake_llm() -> FakeLLM:
    return FakeLLM(response_text=_STRUCTURED_RESPONSE)


@pytest.fixture()
def fake_retrieval() -> FakeRetrievalProvider:
    return FakeRetrievalProvider()


@pytest.fixture()
def client(fake_llm: FakeLLM, fake_retrieval: FakeRetrievalProvider) -> Iterator[TestClient]:
    get_settings.cache_clear()
    app = create_app()

    def _fake_tutor_service() -> TutorService:
        return TutorService(orchestrator=AIOrchestrator(), retrieval_service=fake_retrieval, llm_provider=fake_llm)

    app.dependency_overrides[get_tutor_service] = _fake_tutor_service

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    get_settings.cache_clear()


class TestChatEndpointSuccess:
    def test_returns_200_with_a_structured_tutor_response(self, client: TestClient) -> None:
        response = client.post("/api/v1/chat", json={"text": "What is photosynthesis?"})

        assert response.status_code == 200, response.text
        data = response.json()["data"]
        assert data["answer"] == "Photosynthesis is how plants make food using sunlight."
        assert data["key_points"] == ["Uses sunlight", "Produces glucose and oxygen"]
        assert data["examples"] == ["A green leaf absorbing sunlight"]
        assert data["practice_questions"] == ["What gas do plants release during photosynthesis?"]
        assert data["learning_outcomes"] == ["Explain the process of photosynthesis"]
        assert 0.0 <= data["confidence"] <= 1.0

    def test_response_metadata_proves_the_full_pipeline_ran(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/chat", json={"text": "What is photosynthesis?", "subject_area": "science"}
        )

        data = response.json()["data"]
        # Top-level fields (promoted from metadata for frontend convenience)
        assert data["request_id"]  # non-empty UUID string
        assert data["conversation_id"] is None  # no conversation_id in request
        assert isinstance(data["sources"], list)  # may be empty in fake-retrieval tests

        # Typed metadata object (no longer dict[str,Any])
        metadata = data["metadata"]
        assert metadata["intent"] == "tutor"
        assert metadata["skill_name"] == "tutor_skill"
        assert metadata["llm_provider"] == "fake"
        assert metadata["response_is_structured"] is True
        assert metadata["prompt_tokens_estimated"] > 0
        assert "retrieved_count" in metadata
        assert "rubric_code" in metadata
        assert "rubric_score" in metadata

    def test_accepts_full_curriculum_scoping_fields(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/chat",
            json={
                "text": "What is photosynthesis?",
                "subject_area": "science",
                "grade_or_year": "P5",
                "education_level": "primary",
                "curriculum_version_id": "ug-ncdc-2020",
            },
        )

        assert response.status_code == 200, response.text

    def test_retrieval_and_llm_were_genuinely_invoked(
        self, client: TestClient, fake_retrieval: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        client.post("/api/v1/chat", json={"text": "What is photosynthesis?"})

        assert len(fake_retrieval.received_queries) == 1
        assert len(fake_llm.received_requests) == 1
        assert "What is photosynthesis?" in fake_llm.received_requests[0].prompt


class TestChatEndpointErrors:
    def test_blank_text_returns_422(self, client: TestClient) -> None:
        response = client.post("/api/v1/chat", json={"text": "   "})
        assert response.status_code == 422

    def test_topic_code_without_subject_area_returns_400(self, client: TestClient) -> None:
        response = client.post("/api/v1/chat", json={"text": "hi", "topic_code": "T-003"})

        assert response.status_code == 400
        assert response.json()["error"]["code"] == "http_400"

    def test_retrieval_failure_returns_502(
        self, client: TestClient, fake_retrieval: FakeRetrievalProvider
    ) -> None:
        fake_retrieval.raise_error = RuntimeError("vector store unavailable")

        response = client.post("/api/v1/chat", json={"text": "What is photosynthesis?"})

        assert response.status_code == 502
        assert response.json()["error"]["code"] == "http_502"

    def test_llm_failure_returns_502(self, client: TestClient, fake_llm: FakeLLM) -> None:
        fake_llm.raise_error = RuntimeError("provider unreachable")

        response = client.post("/api/v1/chat", json={"text": "What is photosynthesis?"})

        assert response.status_code == 502

    def test_invalid_subject_area_returns_422(self, client: TestClient) -> None:
        response = client.post("/api/v1/chat", json={"text": "hi", "subject_area": "not-a-real-subject"})
        assert response.status_code == 422
