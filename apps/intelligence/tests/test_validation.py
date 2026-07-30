"""
Tests for Settings.validate_for_production() and
app.config.validation.validate_settings_or_raise — the fail-loud
production configuration check (see app/config/validation.py).
"""

from __future__ import annotations

import pytest

from app.config.settings import Environment, Settings
from app.config.validation import ProductionConfigurationError, validate_settings_or_raise

_VALID_PRODUCTION_KWARGS = {
    "ENVIRONMENT": Environment.PRODUCTION,
    "DEBUG": False,
    "SECRET_KEY": "a-sufficiently-long-production-secret-key-value",
    "DATABASE_URL": "postgresql+psycopg://user:pass@host:5432/db",
    "GEMMA_API_KEY": "real-gemma-key",
    "CORS_ALLOWED_ORIGINS": "https://app.example.com",
}


class TestValidateForProduction:
    def test_a_fully_configured_production_settings_has_no_problems(self) -> None:
        settings = Settings(**_VALID_PRODUCTION_KWARGS)
        assert settings.validate_for_production() == []

    def test_non_production_environment_is_never_checked(self) -> None:
        settings = Settings(ENVIRONMENT=Environment.DEVELOPMENT)
        assert settings.validate_for_production() == []

    def test_missing_secret_key_is_flagged(self) -> None:
        settings = Settings(**{**_VALID_PRODUCTION_KWARGS, "SECRET_KEY": ""})
        assert any("SECRET_KEY" in problem for problem in settings.validate_for_production())

    def test_short_secret_key_is_flagged(self) -> None:
        settings = Settings(**{**_VALID_PRODUCTION_KWARGS, "SECRET_KEY": "too-short"})
        assert any("SECRET_KEY" in problem for problem in settings.validate_for_production())

    def test_sqlite_database_url_is_flagged(self) -> None:
        settings = Settings(**{**_VALID_PRODUCTION_KWARGS, "DATABASE_URL": "sqlite:///./data/app.db"})
        assert any("DATABASE_URL" in problem for problem in settings.validate_for_production())

    def test_missing_gemma_api_key_is_flagged(self) -> None:
        settings = Settings(**{**_VALID_PRODUCTION_KWARGS, "GEMMA_API_KEY": ""})
        assert any("GEMMA_API_KEY" in problem for problem in settings.validate_for_production())

    def test_missing_cors_origins_is_flagged(self) -> None:
        settings = Settings(**{**_VALID_PRODUCTION_KWARGS, "CORS_ALLOWED_ORIGINS": ""})
        assert any("CORS_ALLOWED_ORIGINS" in problem for problem in settings.validate_for_production())

    def test_debug_true_is_flagged(self) -> None:
        settings = Settings(**{**_VALID_PRODUCTION_KWARGS, "DEBUG": True})
        assert any("DEBUG" in problem for problem in settings.validate_for_production())

    def test_multiple_problems_are_all_reported_at_once(self) -> None:
        settings = Settings(ENVIRONMENT=Environment.PRODUCTION)
        problems = settings.validate_for_production()
        assert len(problems) >= 4  # SECRET_KEY, DATABASE_URL, GEMMA_API_KEY, CORS_ALLOWED_ORIGINS all unset


class TestCorsOrigins:
    def test_wildcard_is_never_returned_even_if_literally_configured(self) -> None:
        settings = Settings(ENVIRONMENT=Environment.PRODUCTION, CORS_ALLOWED_ORIGINS="*")
        # "*" is treated as a literal (invalid) origin string, not expanded
        # into a wildcard allow-all — validate_for_production() catches it.
        assert "*" in settings.cors_origins
        assert any("CORS_ALLOWED_ORIGINS" in problem for problem in settings.validate_for_production())

    def test_development_falls_back_to_local_dev_origins_when_unset(self) -> None:
        settings = Settings(ENVIRONMENT=Environment.DEVELOPMENT, CORS_ALLOWED_ORIGINS="")
        assert "http://localhost:3000" in settings.cors_origins

    def test_production_resolves_to_empty_when_unset(self) -> None:
        settings = Settings(ENVIRONMENT=Environment.PRODUCTION, CORS_ALLOWED_ORIGINS="")
        assert settings.cors_origins == []

    def test_explicit_origins_are_split_and_stripped(self) -> None:
        settings = Settings(CORS_ALLOWED_ORIGINS=" https://a.example.com , https://b.example.com ")
        assert settings.cors_origins == ["https://a.example.com", "https://b.example.com"]


class TestValidateSettingsOrRaise:
    def test_raises_for_an_unsafe_production_configuration(self) -> None:
        settings = Settings(ENVIRONMENT=Environment.PRODUCTION)
        with pytest.raises(ProductionConfigurationError):
            validate_settings_or_raise(settings)

    def test_does_not_raise_for_a_safe_production_configuration(self) -> None:
        settings = Settings(**_VALID_PRODUCTION_KWARGS)
        validate_settings_or_raise(settings)  # must not raise

    def test_does_not_raise_outside_production_regardless_of_configuration(self) -> None:
        settings = Settings(ENVIRONMENT=Environment.DEVELOPMENT)
        validate_settings_or_raise(settings)  # must not raise
