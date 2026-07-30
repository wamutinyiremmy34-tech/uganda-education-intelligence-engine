"""
Tests for the real POST /api/v1/knowledge/upload, /process, /batch, and
GET /knowledge/jobs(/{id}), POST /knowledge/jobs/{id}/retry,
GET /knowledge/statistics endpoints.

Overrides ``get_acquisition_service``/``get_upload_registry`` with a fast,
``tmp_path``-backed pair — no real embedding model or ChromaDB load —
matching ``test_cbt_endpoints.py``'s established dependency-override
pattern for integration tests of real (non-stub) routes.

Also overrides ``get_current_user`` with a fixed ``teacher`` account: every
route in this router now requires ``teacher``/``administrator``/
``super_administrator`` (see ``app/api/v1/knowledge/routes.py``) — this
override satisfies that check the same way FastAPI's dependency-override
mechanism satisfies any other dependency, without exercising the real JWT
flow (that's ``tests/api/v1/test_auth_endpoints.py``'s job).
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.acquisition.services.acquisition_service import AcquisitionService
from app.acquisition.upload.registry import FilesystemUploadRegistry
from app.api.dependencies.acquisition import get_acquisition_service, get_upload_registry
from app.api.dependencies.auth import get_current_user
from app.auth.models.enums import UserRole
from app.auth.schemas.user import User
from app.config.settings import get_settings
from app.main import create_app

_TEST_TEACHER = User(
    id="00000000-0000-0000-0000-000000000001",
    email="teacher@example.com",
    name="Test Teacher",
    role=UserRole.TEACHER,
    is_active=True,
    created_at=datetime.now(tz=UTC),
    updated_at=datetime.now(tz=UTC),
)

MATHEMATICS_SYLLABUS_TEXT = """\
Mathematics Primary Five Syllabus
==================================

Introduction
------------
This unit introduces learners to fractions and their applications.

## Learning Outcomes
By the end of this topic, the learner should be able to:
- Identify proper and improper fractions
- Add fractions with the same denominator

## Topic: Fractions

A fraction represents a part of a whole.
The number on top is called the numerator.
The number on the bottom is called the denominator.

## Examples
1. Write 3/4 as a fraction in words: three quarters
2. Add 1/5 + 2/5 = 3/5

## Assessment
Answer the following questions:
1. What is 1/4 + 2/4?
2. Is 5/3 a proper or improper fraction?
"""


@pytest.fixture()
def client(tmp_path: Path) -> Iterator[TestClient]:
    get_settings.cache_clear()
    app = create_app()

    # Shared instances for the whole test — a fresh instance per request (as
    # a bare dependency-override function would give) would mean a fresh,
    # empty job repository too, so /process could never find what /upload
    # had just registered in the previous request.
    upload_registry = FilesystemUploadRegistry(tmp_path / "uploads")
    acquisition_service = AcquisitionService()
    app.dependency_overrides[get_upload_registry] = lambda: upload_registry
    app.dependency_overrides[get_acquisition_service] = lambda: acquisition_service
    app.dependency_overrides[get_current_user] = lambda: _TEST_TEACHER

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    get_settings.cache_clear()


def _upload(client: TestClient, filename: str = "mathematics_p5.txt", content: bytes | None = None) -> str:
    body = content if content is not None else MATHEMATICS_SYLLABUS_TEXT.encode("utf-8")
    response = client.post("/api/v1/knowledge/upload", files={"file": (filename, body, "text/plain")})
    assert response.status_code == 200, response.text
    document_id: str = response.json()["data"]["document_id"]
    return document_id


class TestUpload:
    def test_upload_returns_a_document_id(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/knowledge/upload",
            files={"file": ("syllabus.txt", b"content", "text/plain")},
        )

        assert response.status_code == 200
        data = response.json()["data"]
        assert data["filename"] == "syllabus.txt"
        assert data["status"] == "received"
        assert data["document_id"]


class TestProcess:
    def test_process_generates_ckos_and_embeds(self, client: TestClient) -> None:
        document_id = _upload(client)

        response = client.post("/api/v1/knowledge/process", json={"document_id": document_id})

        assert response.status_code == 200, response.text
        data = response.json()["data"]
        assert data["document_id"] == document_id
        assert data["status"] == "embedded"
        assert len(data["cko_ids"]) >= 1
        assert data["quality_passed"] is True

    def test_process_of_unknown_document_id_returns_404(self, client: TestClient) -> None:
        response = client.post("/api/v1/knowledge/process", json={"document_id": "nope"})
        assert response.status_code == 404

    def test_generated_job_reports_the_clean_original_filename(self, client: TestClient) -> None:
        """
        Regression test: the resulting AcquisitionJob's filename (surfaced
        via GET /knowledge/jobs) must be the clean filename the client
        uploaded, not an internal storage-uniqueness artifact like an
        upload-id prefix.
        """
        document_id = _upload(client, filename="mathematics_p5.txt")
        client.post("/api/v1/knowledge/process", json={"document_id": document_id})

        jobs_response = client.get("/api/v1/knowledge/jobs")

        assert jobs_response.json()["data"]["jobs"][0]["filename"] == "mathematics_p5.txt"

    def test_process_of_an_unprocessable_document_reports_errors(self, client: TestClient) -> None:
        document_id = _upload(client, filename="empty.txt", content=b"")

        response = client.post("/api/v1/knowledge/process", json={"document_id": document_id})

        assert response.status_code == 200
        data = response.json()["data"]
        assert data["cko_ids"] == []
        assert any("empty" in e.lower() for e in data["errors"])


class TestBatch:
    def test_batch_processes_every_document(self, client: TestClient) -> None:
        first = _upload(client, filename="a.txt")
        second = _upload(client, filename="b.txt")

        response = client.post("/api/v1/knowledge/batch", json={"document_ids": [first, second]})

        assert response.status_code == 200, response.text
        data = response.json()["data"]
        assert len(data["job_ids"]) == 2
        assert data["batch_id"]

    def test_batch_of_unknown_document_id_returns_404(self, client: TestClient) -> None:
        response = client.post("/api/v1/knowledge/batch", json={"document_ids": ["nope"]})
        assert response.status_code == 404

    def test_batch_rejects_an_empty_document_id_list(self, client: TestClient) -> None:
        response = client.post("/api/v1/knowledge/batch", json={"document_ids": []})
        assert response.status_code == 422


class TestJobs:
    def test_list_jobs_after_processing(self, client: TestClient) -> None:
        document_id = _upload(client)
        client.post("/api/v1/knowledge/process", json={"document_id": document_id})

        response = client.get("/api/v1/knowledge/jobs")

        assert response.status_code == 200
        data = response.json()["data"]
        assert data["total"] == 1
        assert data["jobs"][0]["status"] == "embedded"

    def test_list_jobs_filters_by_status(self, client: TestClient) -> None:
        good_id = _upload(client, filename="good.txt")
        bad_id = _upload(client, filename="empty.txt", content=b"")
        client.post("/api/v1/knowledge/process", json={"document_id": good_id})
        client.post("/api/v1/knowledge/process", json={"document_id": bad_id})

        response = client.get("/api/v1/knowledge/jobs", params={"status": "embedded"})

        data = response.json()["data"]
        assert data["total"] == 1
        assert data["jobs"][0]["status"] == "embedded"

    def test_get_job_detail(self, client: TestClient) -> None:
        document_id = _upload(client)
        client.post("/api/v1/knowledge/process", json={"document_id": document_id})
        job_id = client.get("/api/v1/knowledge/jobs").json()["data"]["jobs"][0]["job_id"]

        response = client.get(f"/api/v1/knowledge/jobs/{job_id}")

        assert response.status_code == 200
        assert response.json()["data"]["job_id"] == job_id

    def test_get_job_detail_unknown_returns_404(self, client: TestClient) -> None:
        response = client.get("/api/v1/knowledge/jobs/nope")
        assert response.status_code == 404

    def test_retry_a_failed_job(self, client: TestClient) -> None:
        document_id = _upload(client, filename="empty.txt", content=b"")
        client.post("/api/v1/knowledge/process", json={"document_id": document_id})
        failed_job_id = client.get("/api/v1/knowledge/jobs").json()["data"]["jobs"][0]["job_id"]

        response = client.post(f"/api/v1/knowledge/jobs/{failed_job_id}/retry")

        # Retried with the same (still-empty) content — fails again, but as a
        # NEW job, proving retry actually re-ran the pipeline rather than
        # just echoing the original.
        assert response.status_code == 200, response.text
        assert response.json()["data"]["job_id"] != failed_job_id

    def test_retry_of_unknown_job_returns_404(self, client: TestClient) -> None:
        response = client.post("/api/v1/knowledge/jobs/nope/retry")
        assert response.status_code == 404

    def test_retry_of_a_healthy_job_returns_409(self, client: TestClient) -> None:
        document_id = _upload(client)
        client.post("/api/v1/knowledge/process", json={"document_id": document_id})
        job_id = client.get("/api/v1/knowledge/jobs").json()["data"]["jobs"][0]["job_id"]

        response = client.post(f"/api/v1/knowledge/jobs/{job_id}/retry")

        assert response.status_code == 409


class TestStatistics:
    def test_statistics_reflect_processed_documents(self, client: TestClient) -> None:
        document_id = _upload(client)
        client.post("/api/v1/knowledge/process", json={"document_id": document_id})

        response = client.get("/api/v1/knowledge/statistics")

        assert response.status_code == 200
        data = response.json()["data"]
        assert data["documents_processed"] == 1
        assert data["ckos_generated"] >= 1
        assert data["embedded_count"] == data["ckos_generated"]

    def test_statistics_of_an_empty_repository_are_zeroed(self, client: TestClient) -> None:
        response = client.get("/api/v1/knowledge/statistics")

        assert response.status_code == 200
        data = response.json()["data"]
        assert data["documents_processed"] == 0
        assert data["failed_documents"] == []
