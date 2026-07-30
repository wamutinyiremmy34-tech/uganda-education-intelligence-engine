"""Tests for app.auth.security.jwt — access/refresh token issuance and verification."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import jwt as pyjwt
import pytest

from app.auth.models.enums import UserRole
from app.auth.security import jwt as jwt_security
from app.config.settings import Settings


@pytest.fixture()
def settings() -> Settings:
    return Settings(SECRET_KEY="a-perfectly-fine-test-signing-key-value")


class TestCreateAccessToken:
    def test_decodes_back_to_the_same_user_and_role(self, settings: Settings) -> None:
        token = jwt_security.create_access_token(settings, user_id="user-1", role=UserRole.TEACHER)

        payload = jwt_security.decode_token(settings, token, expected_type=jwt_security.TokenType.ACCESS)

        assert payload.user_id == "user-1"
        assert payload.role == UserRole.TEACHER
        assert payload.token_type == jwt_security.TokenType.ACCESS

    def test_a_refresh_token_is_rejected_where_an_access_token_is_expected(self, settings: Settings) -> None:
        refresh_token, _, _ = jwt_security.create_refresh_token(settings, user_id="user-1", role=UserRole.STUDENT)

        with pytest.raises(jwt_security.InvalidTokenError):
            jwt_security.decode_token(settings, refresh_token, expected_type=jwt_security.TokenType.ACCESS)


class TestCreateRefreshToken:
    def test_returns_a_token_jti_and_future_expiry(self, settings: Settings) -> None:
        token, jti, expires_at = jwt_security.create_refresh_token(settings, user_id="user-1", role=UserRole.STUDENT)

        assert token
        assert jti
        assert expires_at > datetime.now(tz=UTC)

    def test_decoded_jti_matches_the_returned_jti(self, settings: Settings) -> None:
        token, jti, _ = jwt_security.create_refresh_token(settings, user_id="user-1", role=UserRole.STUDENT)

        payload = jwt_security.decode_token(settings, token, expected_type=jwt_security.TokenType.REFRESH)

        assert payload.jti == jti


class TestDecodeToken:
    def test_malformed_token_raises_invalid_token_error(self, settings: Settings) -> None:
        with pytest.raises(jwt_security.InvalidTokenError):
            jwt_security.decode_token(settings, "not-a-jwt", expected_type=jwt_security.TokenType.ACCESS)

    def test_expired_token_raises_invalid_token_error(self, settings: Settings) -> None:
        expired_claims = {
            "sub": "user-1",
            "role": UserRole.STUDENT.value,
            "type": jwt_security.TokenType.ACCESS.value,
            "jti": "some-jti",
            "iat": datetime.now(tz=UTC) - timedelta(hours=2),
            "exp": datetime.now(tz=UTC) - timedelta(hours=1),
        }
        expired_token = pyjwt.encode(expired_claims, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

        with pytest.raises(jwt_security.InvalidTokenError):
            jwt_security.decode_token(settings, expired_token, expected_type=jwt_security.TokenType.ACCESS)

    def test_token_signed_with_a_different_key_is_rejected(self, settings: Settings) -> None:
        other_settings = Settings(SECRET_KEY="a-totally-different-signing-key-value")
        token = jwt_security.create_access_token(other_settings, user_id="user-1", role=UserRole.STUDENT)

        with pytest.raises(jwt_security.InvalidTokenError):
            jwt_security.decode_token(settings, token, expected_type=jwt_security.TokenType.ACCESS)


class TestHashToken:
    def test_is_deterministic(self) -> None:
        assert jwt_security.hash_token("some-token") == jwt_security.hash_token("some-token")

    def test_different_tokens_hash_differently(self) -> None:
        assert jwt_security.hash_token("token-a") != jwt_security.hash_token("token-b")

    def test_never_returns_the_raw_token(self) -> None:
        assert jwt_security.hash_token("some-token") != "some-token"
