"""
AIOrchestrator — coordinates capability routing and LLM provider calls.

The orchestrator is the single entry-point for all AI inference work.
It receives a request, determines which capability is needed, delegates
to the correct LLM provider, and returns a structured response.

Concrete capability handlers (tutor, assessment, curriculum, …) will be
registered here as the platform grows. For now the orchestrator validates
inputs and delegates every request to the configured LLM provider.
"""

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from app.engine.llm.base import BaseLLM, GenerateRequest, GenerateResponse
from app.utils.logging import get_logger

logger = get_logger(__name__)


class Capability(StrEnum):
    """
    Known AI capabilities the orchestrator can route to.

    New capabilities should be registered here before implementing handlers.
    """

    TUTOR = "tutor"
    ASSESSMENT = "assessment"
    CURRICULUM = "curriculum"
    GENERAL = "general"


@dataclass
class OrchestratorRequest:
    """
    Unified request envelope for all orchestrator calls.

    Fields
    ------
    capability:  Which AI capability to invoke.
    prompt:      The user-facing input text.
    context:     Optional dict of structured context (e.g. subject, grade).
    max_tokens:  Upper bound on generated tokens.
    temperature: Sampling temperature (0 = deterministic, 1 = creative).
    metadata:    Arbitrary pass-through data for logging / tracing.
    """

    capability: Capability
    prompt: str
    context: dict[str, Any] = field(default_factory=dict)
    max_tokens: int = 1024
    temperature: float = 0.7
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class OrchestratorResponse:
    """Structured response returned to callers after orchestration."""

    capability: Capability
    text: str
    provider: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    finish_reason: str
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


class AIOrchestrator:
    """
    Central AI request router.

    Responsibilities
    ----------------
    1. Receive an ``OrchestratorRequest``.
    2. Determine the required capability.
    3. Build the appropriate ``GenerateRequest`` for the LLM provider.
    4. Call the provider and map the result to an ``OrchestratorResponse``.

    The LLM provider is injected at construction time, keeping this class
    fully testable without live API calls.

    Usage (via FastAPI DI)::

        orchestrator = AIOrchestrator(llm=get_llm_provider())
        response = await orchestrator.process(request)
    """

    def __init__(self, llm: BaseLLM) -> None:
        self._llm = llm

    async def process(self, request: OrchestratorRequest) -> OrchestratorResponse:
        """
        Main entry-point: receive, route, call, and return.

        Args:
            request: Structured orchestrator request.

        Returns:
            ``OrchestratorResponse`` with the generated text and metadata.

        Raises:
            ValueError: For unsupported or invalid capabilities.
            RuntimeError: If the underlying LLM provider is not initialised.
        """
        logger.info(
            "orchestrator.process.start",
            capability=request.capability,
            prompt_length=len(request.prompt),
            metadata=request.metadata,
        )

        # Route to capability-specific prompt builder
        generate_request = self._build_generate_request(request)

        # Delegate to the LLM provider
        llm_response: GenerateResponse = await self._llm.generate(generate_request)

        response = OrchestratorResponse(
            capability=request.capability,
            text=llm_response.text,
            provider=llm_response.provider,
            model=llm_response.model,
            prompt_tokens=llm_response.prompt_tokens,
            completion_tokens=llm_response.completion_tokens,
            finish_reason=llm_response.finish_reason,
            metadata={**request.metadata, **llm_response.metadata},
        )

        logger.info(
            "orchestrator.process.complete",
            capability=request.capability,
            provider=response.provider,
            total_tokens=response.total_tokens,
            finish_reason=response.finish_reason,
        )

        return response

    # ── Private helpers ────────────────────────────────────────────────────

    def _build_generate_request(
        self, request: OrchestratorRequest
    ) -> GenerateRequest:
        """
        Map an OrchestratorRequest to a provider-level GenerateRequest.

        Each capability may apply a different system prompt or parameter
        set. Handlers will be extracted into dedicated modules as the
        platform grows.
        """
        match request.capability:
            case Capability.TUTOR:
                prompt = self._apply_tutor_template(request)
            case Capability.ASSESSMENT:
                prompt = self._apply_assessment_template(request)
            case Capability.CURRICULUM:
                prompt = self._apply_curriculum_template(request)
            case Capability.GENERAL | _:
                prompt = request.prompt

        return GenerateRequest(
            prompt=prompt,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
            metadata=request.metadata,
        )

    # ── Capability templates (stubs) ───────────────────────────────────────
    # Each method will eventually load a Jinja2 template from app/engine/prompts/.

    def _apply_tutor_template(self, request: OrchestratorRequest) -> str:
        """TODO: load tutor system prompt and inject context."""
        return f"[TUTOR] {request.prompt}"

    def _apply_assessment_template(self, request: OrchestratorRequest) -> str:
        """TODO: load assessment system prompt and inject context."""
        return f"[ASSESSMENT] {request.prompt}"

    def _apply_curriculum_template(self, request: OrchestratorRequest) -> str:
        """TODO: load curriculum system prompt and inject context."""
        return f"[CURRICULUM] {request.prompt}"
