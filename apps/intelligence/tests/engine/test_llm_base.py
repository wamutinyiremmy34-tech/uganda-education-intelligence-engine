"""
Tests for the BaseLLM abstract contract, GenerateRequest, GenerateResponse,
and HealthStatus (app.engine.llm.base).

A minimal stub subclass exercises the ABC's contract without depending on
any concrete provider.
"""

from __future__ import annotations

import pytest

from app.engine.llm.base import BaseLLM, GenerateRequest, GenerateResponse, HealthStatus


class _StubLLM(BaseLLM):
    """Minimal concrete BaseLLM used only to test the abstract contract."""

    def __init__(self) -> None:
        self.initialized = False

    async def initialize(self) -> None:
        self.initialized = True

    async def generate(self, request: GenerateRequest) -> GenerateResponse:
        return GenerateResponse(text=f"stub: {request.prompt}", model="stub-model", provider="stub")

    async def health(self) -> HealthStatus:
        return HealthStatus(provider="stub", model="stub-model", is_healthy=self.initialized)

    def provider_name(self) -> str:
        return "stub"


class TestGenerateRequest:
    def test_defaults(self) -> None:
        request = GenerateRequest(prompt="hello")

        assert request.max_tokens == 1024
        assert request.temperature == 0.7
        assert request.stop_sequences == []
        assert request.metadata == {}

    def test_accepts_overrides(self) -> None:
        request = GenerateRequest(prompt="hello", max_tokens=42, temperature=0.1, stop_sequences=["STOP"])

        assert request.max_tokens == 42
        assert request.temperature == 0.1
        assert request.stop_sequences == ["STOP"]


class TestGenerateResponse:
    def test_total_tokens_sums_prompt_and_completion(self) -> None:
        response = GenerateResponse(
            text="x", model="m", provider="p", prompt_tokens=3, completion_tokens=5
        )

        assert response.total_tokens == 8

    def test_defaults(self) -> None:
        response = GenerateResponse(text="x", model="m", provider="p")

        assert response.prompt_tokens == 0
        assert response.completion_tokens == 0
        assert response.finish_reason == "stop"
        assert response.metadata == {}


class TestHealthStatus:
    def test_defaults(self) -> None:
        health = HealthStatus(provider="p", model="m", is_healthy=True)

        assert health.message == ""
        assert health.details == {}


class TestBaseLLMContract:
    async def test_stub_implements_full_lifecycle(self) -> None:
        llm = _StubLLM()
        assert llm.provider_name() == "stub"

        health_before = await llm.health()
        assert health_before.is_healthy is False

        await llm.initialize()
        response = await llm.generate(GenerateRequest(prompt="hi"))
        assert response.text == "stub: hi"

        health_after = await llm.health()
        assert health_after.is_healthy is True

    def test_cannot_instantiate_the_abstract_base_directly(self) -> None:
        with pytest.raises(TypeError):
            BaseLLM()  # type: ignore[abstract]
