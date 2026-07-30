"""
Tests for the real POST /api/v1/auth/register, /login, /refresh, /logout,
GET /api/v1/auth/me, and PATCH /api/v1/auth/users/{id}/role endpoints —
end to end through the real ``AuthService``/SQL repositories, against an
isolated in-memory SQLite database (see the ``client`` fixture below).
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dependencies.db import get_db_session
from app.config.settings import get_settings
from app.db.models import Base
from app.main import create_app


@pytest.fixture()
def client() -> Iterator[TestClient]:
    get_settings.cache_clear()
    app = create_app()

    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def _override_get_db_session() -> Iterator[object]:
        session = session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_db_session] = _override_get_db_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    engine.dispose()
    get_settings.cache_clear()


def _register(client: TestClient, email: str = "student@example.com", password: str = "password123") -> dict:
    response = client.post(
        "/api/v1/auth/register", json={"email": email, "name": "A Student", "password": password}
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


def _login(client: TestClient, email: str = "student@example.com", password: str = "password123") -> dict:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["data"]


class TestRegister:
    def test_returns_201_with_a_student_role(self, client: TestClient) -> None:
        data = _register(client)
        assert data["role"] == "student"
        assert data["email"] == "student@example.com"
        assert "hashed_password" not in data

    def test_duplicate_email_returns_409(self, client: TestClient) -> None:
        _register(client)
        response = client.post(
            "/api/v1/auth/register",
            json={"email": "student@example.com", "name": "Someone Else", "password": "password123"},
        )
        assert response.status_code == 409

    def test_invalid_email_returns_422(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/auth/register", json={"email": "not-an-email", "name": "X", "password": "password123"}
        )
        assert response.status_code == 422

    def test_short_password_returns_422(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/auth/register", json={"email": "short@example.com", "name": "X", "password": "short"}
        )
        assert response.status_code == 422

    def test_cannot_self_assign_an_elevated_role(self, client: TestClient) -> None:
        # RegisterRequest has no `role` field at all — an attempted
        # injection is simply ignored by FastAPI/Pydantic, not honoured.
        response = client.post(
            "/api/v1/auth/register",
            json={"email": "wannabe-admin@example.com", "name": "X", "password": "password123", "role": "super_administrator"},
        )
        assert response.status_code == 201
        assert response.json()["data"]["role"] == "student"


class TestLogin:
    def test_correct_credentials_return_tokens(self, client: TestClient) -> None:
        _register(client)
        data = _login(client)

        assert data["tokens"]["access_token"]
        assert data["tokens"]["refresh_token"]
        assert data["tokens"]["token_type"] == "bearer"
        assert data["user"]["email"] == "student@example.com"

    def test_wrong_password_returns_401(self, client: TestClient) -> None:
        _register(client)
        response = client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": "wrong"})
        assert response.status_code == 401

    def test_unknown_email_returns_401_not_404(self, client: TestClient) -> None:
        # Never reveal whether the account exists — see InvalidCredentialsError.
        response = client.post("/api/v1/auth/login", json={"email": "nobody@example.com", "password": "anything"})
        assert response.status_code == 401


class TestRefresh:
    def test_returns_a_new_token_pair(self, client: TestClient) -> None:
        _register(client)
        tokens = _login(client)["tokens"]

        response = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})

        assert response.status_code == 200
        assert response.json()["data"]["access_token"] != tokens["access_token"]

    def test_a_used_refresh_token_cannot_be_reused(self, client: TestClient) -> None:
        _register(client)
        tokens = _login(client)["tokens"]

        client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
        response = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})

        assert response.status_code == 401

    def test_garbage_token_returns_401(self, client: TestClient) -> None:
        response = client.post("/api/v1/auth/refresh", json={"refresh_token": "not-a-real-token"})
        assert response.status_code == 401


class TestLogout:
    def test_revoked_refresh_token_can_no_longer_be_refreshed(self, client: TestClient) -> None:
        _register(client)
        tokens = _login(client)["tokens"]

        logout_response = client.post("/api/v1/auth/logout", json={"refresh_token": tokens["refresh_token"]})
        assert logout_response.status_code == 200

        refresh_response = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
        assert refresh_response.status_code == 401

    def test_logout_of_an_already_invalid_token_still_returns_200(self, client: TestClient) -> None:
        response = client.post("/api/v1/auth/logout", json={"refresh_token": "not-a-real-token"})
        assert response.status_code == 200


class TestMe:
    def test_returns_the_authenticated_user(self, client: TestClient) -> None:
        _register(client)
        tokens = _login(client)["tokens"]

        response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"})

        assert response.status_code == 200
        assert response.json()["data"]["email"] == "student@example.com"

    def test_missing_token_returns_401(self, client: TestClient) -> None:
        response = client.get("/api/v1/auth/me")
        assert response.status_code == 401

    def test_garbage_token_returns_401(self, client: TestClient) -> None:
        response = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer not-a-real-token"})
        assert response.status_code == 401

    def test_a_refresh_token_is_rejected_as_an_access_token(self, client: TestClient) -> None:
        _register(client)
        tokens = _login(client)["tokens"]

        response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tokens['refresh_token']}"})

        assert response.status_code == 401


class TestUpdateRole:
    def _superadmin_headers(self, client: TestClient) -> dict[str, str]:
        # Bootstrap a super administrator the same way a real deploy would
        # (see app/auth/services/bootstrap.py) — directly through the
        # repository layer via this test's own session-override generator,
        # not a public endpoint (there isn't one for creating the *first*
        # super administrator by design — see app/auth/README.md).
        from app.auth.models.enums import UserRole
        from app.auth.repository.sql.repository import SQLUserRepository
        from app.auth.security.password import hash_password

        session_iter = client.app.dependency_overrides[get_db_session]()
        session = next(session_iter)
        SQLUserRepository(session).create(
            email="superadmin@example.com",
            name="Super Admin",
            hashed_password=hash_password("password123"),
            role=UserRole.SUPER_ADMINISTRATOR,
        )
        session.commit()
        session.close()

        login_data = _login(client, email="superadmin@example.com", password="password123")
        return {"Authorization": f"Bearer {login_data['tokens']['access_token']}"}

    def test_super_administrator_can_promote_a_user(self, client: TestClient) -> None:
        student = _register(client)
        headers = self._superadmin_headers(client)

        response = client.patch(
            f"/api/v1/auth/users/{student['id']}/role", json={"role": "teacher"}, headers=headers
        )

        assert response.status_code == 200, response.text
        assert response.json()["data"]["role"] == "teacher"

    def test_a_student_cannot_promote_anyone(self, client: TestClient) -> None:
        student = _register(client)
        tokens = _login(client)["tokens"]

        response = client.patch(
            f"/api/v1/auth/users/{student['id']}/role",
            json={"role": "administrator"},
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
        )

        assert response.status_code == 403

    def test_unauthenticated_request_returns_401(self, client: TestClient) -> None:
        response = client.patch("/api/v1/auth/users/some-id/role", json={"role": "teacher"})
        assert response.status_code == 401

    def test_unknown_user_id_returns_404(self, client: TestClient) -> None:
        headers = self._superadmin_headers(client)

        response = client.patch("/api/v1/auth/users/does-not-exist/role", json={"role": "teacher"}, headers=headers)

        assert response.status_code == 404
