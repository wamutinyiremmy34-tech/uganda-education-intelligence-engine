"""
Tests for GemmaProvider — the current (placeholder) BaseLLM implementation.

Covers the documented placeholder behaviour explicitly: no real network
calls are made, but the initialise -> generate -> health lifecycle, the
uninitialised-use guard, and the API-key-presence reporting all behave as
specified in the provider's own docstring.
"""

from __future__ import annotations

import pytest

from app.config.settings import Settings
from app.engine.llm.base import GenerateRequest
from app.engine.llm.gemma import GemmaProvider


def _settings(**overrides: object) -> Settings:
    return Settings(**overrides)  # type: ignore[arg-type]


class TestProviderIdentity:
    def test_provider_name_is_gemma(self) -> None:
        assert GemmaProvider(settings=_settings()).provider_name() == "gemma"

    def test_uses_get_settings_when_none_provided(self) -> None:
        provider = GemmaProvider(settings=None)
        assert provider.provider_name() == "gemma"


class TestHealthBeforeInitialise:
    async def test_reports_unhealthy_before_initialize(self) -> None:
        provider = GemmaProvider(settings=_settings())

        health = await provider.health()

        assert health.is_healthy is False
        assert "not initialised" in health.message.lower()


class TestInitialize:
    async def test_initialises_without_api_key(self) -> None:
        provider = GemmaProvider(settings=_settings(GEMMA_API_KEY=""))

        await provider.initialize()
        health = await provider.health()

        assert health.is_healthy is True
        assert health.details["api_key_configured"] is False
        assert health.details["placeholder"] is True

    async def test_initialises_with_api_key(self) -> None:
        provider = GemmaProvider(settings=_settings(GEMMA_API_KEY="test-key-123"))

        await provider.initialize()
        health = await provider.health()

        assert health.details["api_key_configured"] is True


class TestGenerate:
    async def test_raises_runtime_error_before_initialize(self) -> None:
        provider = GemmaProvider(settings=_settings())

        with pytest.raises(RuntimeError, match="initialize"):
            await provider.generate(GenerateRequest(prompt="hello"))

    async def test_returns_placeholder_response_after_initialize(self) -> None:
        # Explicit empty key: a real .env in this repo may carry a
        # placeholder (non-empty) GEMMA_API_KEY for local dev — tests must
        # not depend on that ambient value to reach placeholder mode.
        settings = _settings(GEMMA_API_KEY="")
        provider = GemmaProvider(settings=settings)
        await provider.initialize()

        response = await provider.generate(GenerateRequest(prompt="What is a fraction?"))

        assert response.provider == "gemma"
        assert response.model == settings.GEMMA_MODEL
        assert "PLACEHOLDER" in response.text
        assert response.metadata["placeholder"] is True
        assert response.prompt_tokens > 0
        assert response.completion_tokens > 0
        assert response.finish_reason == "stop"

    async def test_truncates_long_prompts_in_the_placeholder_text(self) -> None:
        provider = GemmaProvider(settings=_settings(GEMMA_API_KEY=""))
        await provider.initialize()
        long_prompt = "x" * 200

        response = await provider.generate(GenerateRequest(prompt=long_prompt))

        assert "..." in response.text

    async def test_short_prompts_are_not_truncated(self) -> None:
        provider = GemmaProvider(settings=_settings(GEMMA_API_KEY=""))
        await provider.initialize()

        response = await provider.generate(GenerateRequest(prompt="short"))

        assert "..." not in response.text
