"""
Tests for app.config.settings — Environment/is_production/is_debug branches
and the get_settings() caching behaviour, none of which were previously
exercised directly (only indirectly through untested API-layer code).
"""

from __future__ import annotations

from app.config.settings import Environment, Settings, get_settings


class TestIsProduction:
    def test_true_only_in_production(self) -> None:
        assert Settings(ENVIRONMENT=Environment.PRODUCTION).is_production is True

    def test_false_outside_production(self) -> None:
        assert Settings(ENVIRONMENT=Environment.DEVELOPMENT).is_production is False
        assert Settings(ENVIRONMENT=Environment.STAGING).is_production is False
        assert Settings(ENVIRONMENT=Environment.TEST).is_production is False


class TestIsDebug:
    def test_true_when_debug_flag_set_regardless_of_environment(self) -> None:
        settings = Settings(ENVIRONMENT=Environment.PRODUCTION, DEBUG=True)
        assert settings.is_debug is True

    def test_true_in_development_even_without_the_flag(self) -> None:
        settings = Settings(ENVIRONMENT=Environment.DEVELOPMENT, DEBUG=False)
        assert settings.is_debug is True

    def test_false_in_production_without_the_flag(self) -> None:
        settings = Settings(ENVIRONMENT=Environment.PRODUCTION, DEBUG=False)
        assert settings.is_debug is False

    def test_false_in_staging_without_the_flag(self) -> None:
        settings = Settings(ENVIRONMENT=Environment.STAGING, DEBUG=False)
        assert settings.is_debug is False


class TestGetSettingsCaching:
    def test_returns_a_cached_singleton(self) -> None:
        get_settings.cache_clear()
        first = get_settings()
        second = get_settings()

        assert first is second
        get_settings.cache_clear()

    def test_cache_clear_produces_a_new_instance(self) -> None:
        get_settings.cache_clear()
        first = get_settings()
        get_settings.cache_clear()
        second = get_settings()

        assert first is not second
        get_settings.cache_clear()
