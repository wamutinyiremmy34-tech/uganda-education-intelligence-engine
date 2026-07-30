"""
BaseLLM — abstract contract every LLM provider must implement.

All providers follow the same interface so the orchestrator and the rest of
the application remain decoupled from any concrete LLM implementation.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class GenerateRequest:
    """Input payload for a generation request."""

    prompt: str
    max_tokens: int = 1024
    temperature: float = 0.7
    stop_sequences: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    response_mime_type: str = "text/plain"
    """Set to "application/json" to request structured JSON output from providers that support it."""


@dataclass
class GenerateResponse:
    """Structured response returned by every LLM provider."""

    text: str
    model: str
    provider: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    finish_reason: str = "stop"
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


@dataclass
class HealthStatus:
    """Health information reported by a provider."""

    provider: str
    model: str
    is_healthy: bool
    message: str = ""
    details: dict[str, Any] = field(default_factory=dict)


class BaseLLM(ABC):
    """
    Abstract base class for all LLM providers.

    Concrete providers MUST implement:
      - ``initialize``  — validate credentials, warm up client
      - ``generate``    — call the model and return a structured response
      - ``health``      — lightweight connectivity / readiness check

    Providers SHOULD be treated as long-lived singletons managed by the
    dependency-injection layer.
    """

    @abstractmethod
    async def initialize(self) -> None:
        """
        Prepare the provider for use.

        Called once during application startup. Implementations should:
        - Validate that required credentials/config are present.
        - Create any reusable client objects (e.g. httpx.AsyncClient).
        - Raise ``RuntimeError`` if the provider cannot be initialised.
        """
        ...

    @abstractmethod
    async def generate(self, request: GenerateRequest) -> GenerateResponse:
        """
        Generate a completion for the given prompt.

        Args:
            request: Structured generation parameters.

        Returns:
            A ``GenerateResponse`` with the model output and usage metadata.

        Raises:
            RuntimeError: If the provider has not been initialised.
            httpx.HTTPError: On transport-level failures.
        """
        ...

    @abstractmethod
    async def health(self) -> HealthStatus:
        """
        Return current provider health without raising exceptions.

        Implementations must catch their own errors internally and reflect
        failure state through ``HealthStatus.is_healthy = False``.
        """
        ...

    @abstractmethod
    def provider_name(self) -> str:
        """Return the canonical provider identifier (e.g. ``'gemma'``)."""
        ...

    async def close(self) -> None:
        """
        Release any resources held by this provider (e.g. an
        ``httpx.AsyncClient``). Called once during application shutdown
        (see ``app/main.py``'s lifespan). Default no-op, deliberately
        concrete rather than abstract — most providers hold nothing that
        needs explicit cleanup; override only if yours does (see
        ``GemmaProvider.close``).
        """
        return None
