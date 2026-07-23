"""
Tests for the real POST /api/v1/cbt/generate and POST /api/v1/cbt/submit
endpoints.

Overrides ``get_cbt_service`` the same way ``test_chat_endpoint.py``
overrides ``get_tutor_service`` — a real ``AIOrchestrator`` plus the
Tutor Skill's own ``FakeRetrievalProvider`` double, keeping this test
fast without touching the lazy-singleton production dependencies.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.ai.orchestrator.orchestrator import AIOrchestrator
from app.ai.skills.cbt.services.cbt_service import CBTService
from app.api.dependencies.cbt import get_cbt_service
from app.config.settings import get_settings
from app.knowledge.objects.factory import CKORepository
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.schemas.enums import SubjectArea
from app.main import create_app
from app.retrieval.models.models import RetrievedItem
from tests.ai.skills.tutor.conftest import FakeRetrievalProvider


def _mathematics_cko() -> CanonicalKnowledgeObject:
    from pathlib import Path

    samples_dir = Path(__file__).parent.parent.parent.parent / "app" / "knowledge" / "objects" / "samples"
    samples = CKORepository.from_directory(samples_dir).list_all()
    return next(cko for cko in samples if cko.subject.subject_area == SubjectArea.MATHEMATICS)


@pytest.fixture()
def fake_retrieval() -> FakeRetrievalProvider:
    provider = FakeRetrievalProvider()
    provider._items = [RetrievedItem(cko=_mathematics_cko(), score=0.9, rank=1)]
    return provider


@pytest.fixture()
def client(fake_retrieval: FakeRetrievalProvider) -> Iterator[TestClient]:
    get_settings.cache_clear()
    app = create_app()

    # One shared CBTService instance for the whole test — a fresh instance per
    # request (as a bare dependency-override function would give) would mean
    # a fresh, empty InMemoryCBTRepository too, so /cbt/submit could never
    # find what /cbt/generate had just created in the previous request.
    cbt_service = CBTService(orchestrator=AIOrchestrator(), retrieval_service=fake_retrieval)
    app.dependency_overrides[get_cbt_service] = lambda: cbt_service

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    get_settings.cache_clear()


class TestCBTGenerateEndpoint:
    def test_returns_200_with_generated_questions(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/cbt/generate", json={"subject_area": "mathematics", "num_questions": 2}
        )

        assert response.status_code == 200, response.text
        data = response.json()["data"]
        assert len(data["questions"]) == 2
        assert data["total_marks"] == sum(q["marks"] for q in data["questions"])

    def test_questions_never_include_the_correct_answer(self, client: TestClient) -> None:
        response = client.post("/api/v1/cbt/generate", json={"subject_area": "mathematics"})

        for question in response.json()["data"]["questions"]:
            assert "correct_answer" not in question
            assert "explanation" not in question

    def test_no_eligible_items_returns_404(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/cbt/generate",
            json={"subject_area": "mathematics", "question_types": ["diagram_labelling"]},
        )

        assert response.status_code == 404

    def test_retrieval_failure_returns_502(self, client: TestClient, fake_retrieval: FakeRetrievalProvider) -> None:
        fake_retrieval.raise_error = RuntimeError("vector store unavailable")

        response = client.post("/api/v1/cbt/generate", json={"subject_area": "mathematics"})

        assert response.status_code == 502

    def test_invalid_subject_area_returns_422(self, client: TestClient) -> None:
        response = client.post("/api/v1/cbt/generate", json={"subject_area": "not-a-real-subject"})
        assert response.status_code == 422

    def test_missing_required_subject_area_returns_422(self, client: TestClient) -> None:
        response = client.post("/api/v1/cbt/generate", json={})
        assert response.status_code == 422


class TestCBTSubmitEndpoint:
    def test_full_round_trip_generate_then_submit(self, client: TestClient) -> None:
        generated = client.post(
            "/api/v1/cbt/generate", json={"subject_area": "mathematics", "num_questions": 1}
        ).json()["data"]
        question = generated["questions"][0]

        response = client.post(
            "/api/v1/cbt/submit",
            json={
                "cbt_id": generated["cbt_id"],
                "answers": [{"question_id": question["question_id"], "submitted_answer": "some answer"}],
            },
        )

        assert response.status_code == 200, response.text
        data = response.json()["data"]
        assert data["cbt_id"] == generated["cbt_id"]
        assert len(data["results"]) == 1
        assert data["results"][0]["correct_answer"]
        assert data["results"][0]["explanation"]

    def test_unknown_cbt_id_returns_404(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/cbt/submit", json={"cbt_id": "does-not-exist", "answers": []}
        )

        assert response.status_code == 404
