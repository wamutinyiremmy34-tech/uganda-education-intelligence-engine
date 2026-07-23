"""
Tests for GemmaProvider's live mode (GEMMA_API_KEY set) — real HTTP
request/response handling via ``httpx.MockTransport``, so these exercise
the actual request-building/response-parsing/retry code paths without
any real network call.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import httpx
import pytest

from app.config.settings import Settings
from app.engine.llm.base import GenerateRequest
from app.engine.llm.gemma import GemmaProvider


def _settings(**overrides: object) -> Settings:
    defaults: dict[str, object] = {"GEMMA_API_KEY": "live-test-key", "GEMMA_MAX_RETRIES": 3}
    defaults.update(overrides)
    return Settings(**defaults)  # type: ignore[arg-type]


def _client_with_transport(handler: Callable[[httpx.Request], httpx.Response]) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        transport=httpx.MockTransport(handler),
        base_url="https://generativelanguage.googleapis.com",
    )


def _success_response(text: str = "Photosynthesis is how plants make food.") -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "candidates": [
                {"content": {"parts": [{"text": text}]}, "finishReason": "STOP"},
            ],
            "usageMetadata": {"promptTokenCount": 42, "candidatesTokenCount": 7},
        },
    )


class TestLiveGenerateSuccess:
    async def test_returns_a_real_parsed_response(self) -> None:
        client = _client_with_transport(lambda request: _success_response())
        provider = GemmaProvider(settings=_settings(), http_client=client)
        await provider.initialize()

        response = await provider.generate(GenerateRequest(prompt="What is photosynthesis?"))

        assert response.text == "Photosynthesis is how plants make food."
        assert response.provider == "gemma"
        assert response.prompt_tokens == 42
        assert response.completion_tokens == 7
        assert response.finish_reason == "stop"
        assert response.metadata["placeholder"] is False

    async def test_sends_the_api_key_as_a_query_param(self) -> None:
        captured: dict[str, httpx.Request] = {}

        def handler(request: httpx.Request) -> httpx.Response:
            captured["request"] = request
            return _success_response()

        client = _client_with_transport(handler)
        provider = GemmaProvider(settings=_settings(GEMMA_API_KEY="secret-key"), http_client=client)
        await provider.initialize()

        await provider.generate(GenerateRequest(prompt="hi"))

        assert captured["request"].url.params["key"] == "secret-key"

    async def test_sends_the_prompt_and_generation_config(self) -> None:
        captured: dict[str, Any] = {}

        def handler(request: httpx.Request) -> httpx.Response:
            import json

            captured["body"] = json.loads(request.content)
            return _success_response()

        client = _client_with_transport(handler)
        provider = GemmaProvider(settings=_settings(), http_client=client)
        await provider.initialize()

        await provider.generate(GenerateRequest(prompt="Explain fractions.", max_tokens=256, temperature=0.2))

        body = captured["body"]
        assert body["contents"][0]["parts"][0]["text"] == "Explain fractions."
        assert body["generationConfig"]["maxOutputTokens"] == 256
        assert body["generationConfig"]["temperature"] == 0.2

    async def test_structured_json_output_sets_response_mime_type(self) -> None:
        captured: dict[str, Any] = {}

        def handler(request: httpx.Request) -> httpx.Response:
            import json

            captured["body"] = json.loads(request.content)
            return _success_response()

        client = _client_with_transport(handler)
        provider = GemmaProvider(settings=_settings(), http_client=client)
        await provider.initialize()

        await provider.generate(GenerateRequest(prompt="hi", response_mime_type="application/json"))

        assert captured["body"]["generationConfig"]["responseMimeType"] == "application/json"

    async def test_no_response_mime_type_by_default(self) -> None:
        captured: dict[str, Any] = {}

        def handler(request: httpx.Request) -> httpx.Response:
            import json

            captured["body"] = json.loads(request.content)
            return _success_response()

        client = _client_with_transport(handler)
        provider = GemmaProvider(settings=_settings(), http_client=client)
        await provider.initialize()

        await provider.generate(GenerateRequest(prompt="hi"))

        assert "responseMimeType" not in captured["body"]["generationConfig"]


class TestLiveGenerateRetries:
    async def test_retries_on_transient_server_error_then_succeeds(self) -> None:
        attempts = {"count": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            attempts["count"] += 1
            if attempts["count"] < 3:
                return httpx.Response(503, json={"error": "unavailable"})
            return _success_response()

        client = _client_with_transport(handler)
        provider = GemmaProvider(settings=_settings(GEMMA_MAX_RETRIES=3), http_client=client)
        await provider.initialize()

        response = await provider.generate(GenerateRequest(prompt="hi"))

        assert attempts["count"] == 3
        assert response.text == "Photosynthesis is how plants make food."

    async def test_exhausts_retries_and_raises(self) -> None:
        attempts = {"count": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            attempts["count"] += 1
            return httpx.Response(503, json={"error": "unavailable"})

        client = _client_with_transport(handler)
        provider = GemmaProvider(settings=_settings(GEMMA_MAX_RETRIES=2), http_client=client)
        await provider.initialize()

        with pytest.raises(RuntimeError, match="failed after 2 attempt"):
            await provider.generate(GenerateRequest(prompt="hi"))

        assert attempts["count"] == 2

    async def test_non_retryable_client_error_fails_immediately(self) -> None:
        attempts = {"count": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            attempts["count"] += 1
            return httpx.Response(401, json={"error": "unauthorized"})

        client = _client_with_transport(handler)
        provider = GemmaProvider(settings=_settings(GEMMA_MAX_RETRIES=3), http_client=client)
        await provider.initialize()

        with pytest.raises(RuntimeError):
            await provider.generate(GenerateRequest(prompt="hi"))

        assert attempts["count"] == 1

    async def test_timeout_is_retried(self) -> None:
        attempts = {"count": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            attempts["count"] += 1
            if attempts["count"] < 2:
                raise httpx.ConnectTimeout("timed out", request=request)
            return _success_response()

        client = _client_with_transport(handler)
        provider = GemmaProvider(settings=_settings(GEMMA_MAX_RETRIES=3), http_client=client)
        await provider.initialize()

        response = await provider.generate(GenerateRequest(prompt="hi"))

        assert attempts["count"] == 2
        assert response.text == "Photosynthesis is how plants make food."

    async def test_empty_candidates_raises(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json={"candidates": []})

        client = _client_with_transport(handler)
        provider = GemmaProvider(settings=_settings(GEMMA_MAX_RETRIES=1), http_client=client)
        await provider.initialize()

        with pytest.raises(RuntimeError):
            await provider.generate(GenerateRequest(prompt="hi"))


class TestHealthInLiveMode:
    async def test_health_reports_live_mode(self) -> None:
        client = _client_with_transport(lambda request: _success_response())
        provider = GemmaProvider(settings=_settings(), http_client=client)
        await provider.initialize()

        health = await provider.health()

        assert health.details["api_key_configured"] is True
        assert health.details["placeholder"] is False
        assert "live" in health.message.lower()
