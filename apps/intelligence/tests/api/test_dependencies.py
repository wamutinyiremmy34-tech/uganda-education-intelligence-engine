"""
Tests for app.api.dependencies.llm — provider selection, the module-level
singleton, and orchestrator construction.

The module-level `_llm_provider_instance` singleton is explicitly reset via
monkeypatch in each test that depends on its state, so these tests are not
order-dependent on whatever other test module happened to run the app
lifespan first.
"""

from __future__ import annotations

import pytest

import app.api.dependencies.llm as llm_module
from app.config.settings import LLMProvider, Settings
from app.engine.llm.base import BaseLLM, GenerateRequest, GenerateResponse, HealthStatus
from app.engine.llm.gemma import GemmaProvider
from app.engine.orchestrator.orchestrator import AIOrchestrator


class _StubLLM(BaseLLM):
    async def initialize(self) -> None:
        pass

    async def generate(self, request: GenerateRequest) -> GenerateResponse:
        return GenerateResponse(text="stub", model="stub-model", provider="stub")

    async def health(self) -> HealthStatus:
        return HealthStatus(provider="stub", model="stub-model", is_healthy=True)

    def provider_name(self) -> str:
        return "stub"


class TestCreateLlmProvider:
    def test_gemma_provider_is_selected_for_the_gemma_setting(self) -> None:
        settings = Settings(LLM_PROVIDER=LLMProvider.GEMMA)

        provider = llm_module.create_llm_provider(settings)

        assert isinstance(provider, GemmaProvider)

    def test_unsupported_provider_raises_value_error(self) -> None:
        settings = Settings(LLM_PROVIDER=LLMProvider.OPENAI)

        with pytest.raises(ValueError, match="Unsupported LLM provider"):
            llm_module.create_llm_provider(settings)


class TestGetLlmProvider:
    def test_raises_runtime_error_before_startup_has_set_a_provider(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(llm_module, "_llm_provider_instance", None)

        with pytest.raises(RuntimeError, match="not been initialised"):
            llm_module.get_llm_provider(settings=Settings())

    def test_returns_the_singleton_once_set(self, monkeypatch: pytest.MonkeyPatch) -> None:
        stub = _StubLLM()
        monkeypatch.setattr(llm_module, "_llm_provider_instance", stub)

        result = llm_module.get_llm_provider(settings=Settings())

        assert result is stub


class TestSetLlmProvider:
    def test_stores_the_provider_for_later_retrieval(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(llm_module, "_llm_provider_instance", None)
        stub = _StubLLM()

        llm_module.set_llm_provider(stub)

        assert llm_module.get_llm_provider(settings=Settings()) is stub


class TestGetOrchestrator:
    def test_wraps_the_given_provider_in_an_orchestrator(self) -> None:
        stub = _StubLLM()

        orchestrator = llm_module.get_orchestrator(llm=stub)

        assert isinstance(orchestrator, AIOrchestrator)
