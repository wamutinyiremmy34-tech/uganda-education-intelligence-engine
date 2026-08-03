"""
HuggingFaceProvider — BaseLLM implementation for the HuggingFace Inference API.

Default model: ``Qwen/Qwen3-8B-Instruct`` — a strong instruction-following
model well-suited to RAG-grounded educational tutoring.

Two modes, selected automatically by whether ``settings.HF_TOKEN`` is set:

- **No token** — placeholder mode: returns deterministic, clearly-marked
  placeholder text with no network call. Mirrors the Gemma provider's
  existing behaviour so local development works with zero credentials.
- **Token present** — live mode: calls the HuggingFace Inference API
  ``/models/{model}`` endpoint, formatting the prompt as a chat-template
  message (``role=user``) so Qwen's instruction-tuning is correctly
  activated. Retries on transient failures (timeouts, 429, 5xx) with
  exponential back-off. Configurable timeout and max-retries via Settings.

RAG compatibility
-----------------
The HuggingFace provider receives the *fully built* prompt from
``TutorPromptBuilder.build()`` — which already embeds retrieved curriculum
context, the student's question, and all system instructions. The provider
wraps that prompt as the ``content`` of a single ``user`` message in the
chat-template format Qwen expects. No RAG logic lives here; retrieval and
prompt building remain untouched upstream.

Chat-template format (HuggingFace Inference API v2 Messages endpoint)
-----------------------------------------------------------------------
POST /models/{model}/v1/chat/completions
{
  "model": "Qwen/Qwen3-8B-Instruct",
  "messages": [{"role": "user", "content": "<full RAG prompt>"}],
  "max_tokens": 1024,
  "temperature": 0.7
}

This mirrors the OpenAI Chat Completions schema, which HuggingFace's
hosted-inference API supports for chat/instruction models. The response
shape is also OpenAI-compatible:
{
  "choices": [{"message": {"content": "..."}, "finish_reason": "stop"}],
  "usage": {"prompt_tokens": N, "completion_tokens": M}
}
"""

from __future__ import annotations

import asyncio
from typing import Any

import httpx

from app.config.settings import Settings, get_settings
from app.engine.llm.base import (
    BaseLLM,
    GenerateRequest,
    GenerateResponse,
    HealthStatus,
)
from app.utils.logging import get_logger

logger = get_logger(__name__)

_PROVIDER_NAME = "huggingface"
_DEFAULT_API_BASE_URL = "https://api-inference.huggingface.co"
_RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})
_RETRY_BACKOFF_BASE_SECONDS = 1.0


def _is_retryable(exc: Exception) -> bool:
    """True if *exc* represents a transient failure worth retrying."""
    if isinstance(exc, httpx.TimeoutException | httpx.TransportError):
        return True
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in _RETRYABLE_STATUS_CODES
    return False


class HuggingFaceProvider(BaseLLM):
    """
    HuggingFace Inference API — BaseLLM implementation.

    Lifecycle
    ---------
    1. Instantiate with a ``Settings`` object (injected via DI).
    2. Call ``await provider.initialize()`` once at application startup.
    3. Use ``await provider.generate(request)`` per inference call.
    4. Call ``await provider.close()`` during application shutdown.

    ``http_client`` is injectable so tests can supply an
    ``httpx.AsyncClient`` backed by a ``MockTransport`` without making
    real network calls.
    """

    def __init__(
        self,
        settings: Settings | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._settings: Settings = settings or get_settings()
        self._initialised: bool = False
        self._model: str = self._settings.HF_MODEL
        self._api_base_url: str = (
            self._settings.HF_API_URL.rstrip("/")
            if self._settings.HF_API_URL
            else _DEFAULT_API_BASE_URL
        )
        self._http_client: httpx.AsyncClient | None = http_client

    # ── BaseLLM interface ──────────────────────────────────────────────────

    def provider_name(self) -> str:
        return _PROVIDER_NAME

    async def initialize(self) -> None:
        """
        Validate configuration and open the HTTP client.

        Raises ``RuntimeError`` in production when ``HF_TOKEN`` is absent —
        placeholder mode is never allowed in a live deployment.
        """
        if not self._settings.HF_TOKEN:
            if self._settings.is_production:
                raise RuntimeError(
                    "HF_TOKEN is not set in production — HuggingFaceProvider cannot start "
                    "in placeholder mode. Set a real HuggingFace API token via HF_TOKEN."
                )
            logger.warning(
                "huggingface_provider.no_token",
                message="HF_TOKEN is not set — running in placeholder mode",
                model=self._model,
            )
        elif self._http_client is None:
            self._http_client = httpx.AsyncClient(
                base_url=self._api_base_url,
                headers={
                    "Authorization": f"Bearer {self._settings.HF_TOKEN}",
                    "Content-Type": "application/json",
                },
                timeout=self._settings.HF_TIMEOUT_SECONDS,
            )

        await asyncio.sleep(0)
        self._initialised = True

        logger.info(
            "huggingface_provider.initialized",
            model=self._model,
            api_base_url=self._api_base_url,
            environment=self._settings.ENVIRONMENT,
            live=bool(self._settings.HF_TOKEN),
            timeout_seconds=self._settings.HF_TIMEOUT_SECONDS if self._settings.HF_TOKEN else None,
            max_retries=self._settings.HF_MAX_RETRIES if self._settings.HF_TOKEN else None,
        )

    async def generate(self, request: GenerateRequest) -> GenerateResponse:
        """
        Generate a completion for *request*.

        The RAG-enriched prompt from ``TutorPromptBuilder`` is passed
        directly as the user message content — no modification. Placeholder
        mode (no token) returns stub text; live mode calls HuggingFace with
        retries.
        """
        if not self._initialised:
            raise RuntimeError(
                "HuggingFaceProvider.initialize() must be called before generate()"
            )

        if not self._settings.HF_TOKEN:
            if self._settings.is_production:
                raise RuntimeError(
                    "HF_TOKEN is not set — generate() must not be called in placeholder "
                    "mode in production. This is a deployment configuration error."
                )
            return self._placeholder_response(request)

        return await self._call_huggingface(request)

    async def health(self) -> HealthStatus:
        """Return current provider health without raising exceptions."""
        if not self._initialised:
            return HealthStatus(
                provider=_PROVIDER_NAME,
                model=self._model,
                is_healthy=False,
                message="Provider not initialised",
            )

        token_present = bool(self._settings.HF_TOKEN)
        return HealthStatus(
            provider=_PROVIDER_NAME,
            model=self._model,
            is_healthy=True,
            message=(
                "Placeholder mode — no live API call made"
                if not token_present
                else f"Configured for live HuggingFace calls ({self._model})"
            ),
            details={
                "api_base_url": self._api_base_url,
                "token_configured": token_present,
                "placeholder": not token_present,
            },
        )

    async def close(self) -> None:
        """Close the underlying HTTP client on application shutdown."""
        if self._http_client is not None:
            await self._http_client.aclose()
            self._http_client = None

    # ── Placeholder mode ───────────────────────────────────────────────────

    def _placeholder_response(self, request: GenerateRequest) -> GenerateResponse:
        logger.debug(
            "huggingface_provider.generate.placeholder",
            model=self._model,
            prompt_length=len(request.prompt),
        )
        placeholder_text = (
            f"[PLACEHOLDER] HuggingFace ({self._model}) response for prompt: "
            f'"{request.prompt[:80]}{"..." if len(request.prompt) > 80 else ""}"'
        )
        return GenerateResponse(
            text=placeholder_text,
            model=self._model,
            provider=_PROVIDER_NAME,
            prompt_tokens=len(request.prompt.split()),
            completion_tokens=len(placeholder_text.split()),
            finish_reason="stop",
            metadata={"placeholder": True},
        )

    # ── Live mode ──────────────────────────────────────────────────────────

    async def _call_huggingface(self, request: GenerateRequest) -> GenerateResponse:
        """
        Call the HuggingFace Inference API (OpenAI-compatible chat endpoint).

        URL strategy
        ------------
        The HuggingFace router (``router.huggingface.co/{provider}``) uses
        the OpenAI-compat path ``/v1/chat/completions`` with the model name
        inside the request body.

        The legacy serverless API (``api-inference.huggingface.co``) used
        ``/models/{model}/v1/chat/completions`` with no model in the body.

        We detect which format to use based on whether ``HF_API_URL``
        contains ``router.huggingface.co``:
          - router host  → ``/v1/chat/completions``  (model in payload)
          - legacy host  → ``/models/{model}/v1/chat/completions``
        """
        assert self._http_client is not None  # guaranteed by initialize() when token is set

        # Determine endpoint path based on API URL format
        is_router = "router.huggingface.co" in self._api_base_url
        if is_router:
            endpoint = "/v1/chat/completions"
        else:
            endpoint = f"/models/{self._model}/v1/chat/completions"

        payload = self._build_payload(request)
        last_exc: Exception | None = None

        for attempt in range(1, self._settings.HF_MAX_RETRIES + 1):
            try:
                response = await self._http_client.post(endpoint, json=payload)
                response.raise_for_status()
                return self._parse_response(response.json(), request)
            except (httpx.TimeoutException, httpx.HTTPStatusError, httpx.TransportError) as exc:
                last_exc = exc
                retryable = _is_retryable(exc)
                logger.warning(
                    "huggingface_provider.generate.attempt_failed",
                    attempt=attempt,
                    max_retries=self._settings.HF_MAX_RETRIES,
                    model=self._model,
                    retryable=retryable,
                    error=str(exc),
                )
                if not retryable or attempt >= self._settings.HF_MAX_RETRIES:
                    break
                await asyncio.sleep(_RETRY_BACKOFF_BASE_SECONDS * attempt)

        raise RuntimeError(
            f"HuggingFace request failed after {self._settings.HF_MAX_RETRIES} "
            f"attempt(s) for model '{self._model}': {last_exc}"
        ) from last_exc

    def _build_payload(self, request: GenerateRequest) -> dict[str, Any]:
        """
        Build the OpenAI-compatible chat completions payload.

        Prompt architecture
        -------------------
        ``TutorPromptBuilder`` produces a single blob that contains:
          - ``TUTOR_SYSTEM_PROMPT`` (instructions + JSON schema)
          - ``## Curriculum Context``
          - ``## Retrieved Knowledge``
          - ``## Student Question``

        We split that blob at the first ``## `` section heading so the
        model-level ``system`` role carries the *instructions* (everything
        before the first data section) and the ``user`` role carries the
        *grounded context + question* (everything from the first section
        heading onward).  This matches how Llama 3, Mistral, and other
        instruction-tuned models expect the chat template to be used.
        """
        # Split: instructions stay in system role; context+question go to user role.
        _SECTION_BOUNDARY = "\n\n## "
        split_idx = request.prompt.find(_SECTION_BOUNDARY)
        if split_idx != -1:
            system_content = request.prompt[:split_idx].strip()
            user_content = request.prompt[split_idx:].strip()
        else:
            # No section headers — whole prompt is user content; keep a short system stub.
            system_content = (
                "You are UEIE, an AI education assistant for Ugandan learners. "
                "Follow the instructions in the user message exactly."
            )
            user_content = request.prompt

        messages: list[dict[str, str]] = [
            {"role": "system", "content": system_content},
            {"role": "user",   "content": user_content},
        ]

        payload: dict[str, Any] = {
            "model":       self._model,
            "messages":    messages,
            "max_tokens":  request.max_tokens,
            "temperature": request.temperature,
        }

        if request.stop_sequences:
            payload["stop"] = request.stop_sequences

        return payload

    def _parse_response(
        self, data: dict[str, Any], request: GenerateRequest
    ) -> GenerateResponse:
        """Parse the OpenAI-compatible response from HuggingFace."""
        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError(
                f"HuggingFace returned no choices for model '{self._model}'. "
                f"Full response: {data}"
            )

        message = choices[0].get("message", {})
        text = message.get("content", "").strip()
        if not text:
            raise RuntimeError(
                f"HuggingFace returned an empty response for model '{self._model}'."
            )

        finish_reason = str(choices[0].get("finish_reason", "stop")).lower()
        usage = data.get("usage") or {}

        return GenerateResponse(
            text=text,
            model=self._model,
            provider=_PROVIDER_NAME,
            prompt_tokens=int(usage.get("prompt_tokens", len(request.prompt.split()))),
            completion_tokens=int(usage.get("completion_tokens", len(text.split()))),
            finish_reason=finish_reason,
            metadata={
                "placeholder": False,
                "api_base_url": self._api_base_url,
            },
        )
