"""
Tests for AIOrchestrator — capability-based prompt templating and provider
delegation (app.engine.orchestrator.orchestrator).

A recording stub BaseLLM captures the GenerateRequest actually sent to the
provider, so each capability's template can be asserted precisely without
depending on GemmaProvider.
"""

from __future__ import annotations

import pytest

from app.engine.llm.base import BaseLLM, GenerateRequest, GenerateResponse, HealthStatus
from app.engine.orchestrator.orchestrator import (
    AIOrchestrator,
    Capability,
    OrchestratorRequest,
)


class _RecordingLLM(BaseLLM):
    def __init__(self) -> None:
        self.received: GenerateRequest | None = None

    async def initialize(self) -> None:
        pass

    async def generate(self, request: GenerateRequest) -> GenerateResponse:
        self.received = request
        return GenerateResponse(
            text=f"echo: {request.prompt}",
            model="stub-model",
            provider="stub",
            prompt_tokens=1,
            completion_tokens=1,
            finish_reason="stop",
            metadata={"stub": True},
        )

    async def health(self) -> HealthStatus:
        return HealthStatus(provider="stub", model="stub-model", is_healthy=True)

    def provider_name(self) -> str:
        return "stub"


@pytest.fixture()
def llm() -> _RecordingLLM:
    return _RecordingLLM()


@pytest.fixture()
def orchestrator(llm: _RecordingLLM) -> AIOrchestrator:
    return AIOrchestrator(llm=llm)


class TestCapabilityTemplates:
    async def test_tutor_capability_applies_tutor_template(
        self, orchestrator: AIOrchestrator, llm: _RecordingLLM
    ) -> None:
        await orchestrator.process(
            OrchestratorRequest(capability=Capability.TUTOR, prompt="Explain fractions")
        )
        assert llm.received is not None
        assert llm.received.prompt == "[TUTOR] Explain fractions"

    async def test_assessment_capability_applies_assessment_template(
        self, orchestrator: AIOrchestrator, llm: _RecordingLLM
    ) -> None:
        await orchestrator.process(
            OrchestratorRequest(capability=Capability.ASSESSMENT, prompt="Quiz me")
        )
        assert llm.received is not None
        assert llm.received.prompt == "[ASSESSMENT] Quiz me"

    async def test_curriculum_capability_applies_curriculum_template(
        self, orchestrator: AIOrchestrator, llm: _RecordingLLM
    ) -> None:
        await orchestrator.process(
            OrchestratorRequest(capability=Capability.CURRICULUM, prompt="Map this topic")
        )
        assert llm.received is not None
        assert llm.received.prompt == "[CURRICULUM] Map this topic"

    async def test_general_capability_passes_the_prompt_through_unchanged(
        self, orchestrator: AIOrchestrator, llm: _RecordingLLM
    ) -> None:
        await orchestrator.process(
            OrchestratorRequest(capability=Capability.GENERAL, prompt="Hello there")
        )
        assert llm.received is not None
        assert llm.received.prompt == "Hello there"


class TestProcess:
    async def test_response_maps_llm_fields_and_merges_metadata(
        self, orchestrator: AIOrchestrator
    ) -> None:
        request = OrchestratorRequest(
            capability=Capability.GENERAL,
            prompt="Hello",
            metadata={"request_id": "abc"},
        )

        response = await orchestrator.process(request)

        assert response.capability == Capability.GENERAL
        assert response.text == "echo: Hello"
        assert response.provider == "stub"
        assert response.model == "stub-model"
        assert response.total_tokens == 2
        assert response.finish_reason == "stop"
        assert response.metadata == {"request_id": "abc", "stub": True}

    async def test_forwards_max_tokens_and_temperature_to_the_provider(
        self, orchestrator: AIOrchestrator, llm: _RecordingLLM
    ) -> None:
        await orchestrator.process(
            OrchestratorRequest(
                capability=Capability.GENERAL, prompt="Hi", max_tokens=42, temperature=0.1
            )
        )

        assert llm.received is not None
        assert llm.received.max_tokens == 42
        assert llm.received.temperature == 0.1

    async def test_defaults_are_applied_when_not_specified(self) -> None:
        request = OrchestratorRequest(capability=Capability.GENERAL, prompt="Hi")

        assert request.max_tokens == 1024
        assert request.temperature == 0.7
        assert request.context == {}
        assert request.metadata == {}
