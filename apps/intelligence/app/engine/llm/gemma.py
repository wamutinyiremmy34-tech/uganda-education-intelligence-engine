"""
GemmaProvider — BaseLLM implementation for Google's Gemma Cloud API.

Two modes, selected automatically by whether ``settings.GEMMA_API_KEY`` is
set:

- **No API key** — placeholder mode: returns deterministic, clearly-marked
  placeholder text with no network call. This is the documented behaviour
  this provider has always had, preserved unchanged so local development
  and the existing test suite (``tests/engine/test_gemma_provider.py``)
  keep working without credentials.
- **API key present** — live mode: calls the Gemma Cloud
  ``generateContent`` endpoint over HTTP (``httpx``), with retries
  (exponential backoff, only for retryable failures — timeouts, 429, and
  5xx) and a configurable timeout, both driven by ``Settings``. Structured
  JSON output is supported via ``GenerateRequest.response_mime_type``.

No request/response API is publicly documented for a service literally
named "Gemma Cloud" — this targets the well-documented Google Generative
Language API request/response shape (the same family of API Gemini/Gemma
models are served through), with the base URL, model, and API key all
externally configurable via ``Settings`` so this can be pointed at a
different real endpoint by configuration alone if needed, without any
code change.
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

_PLACEHOLDER_PROVIDER = "gemma"
_RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})
_RETRY_BACKOFF_BASE_SECONDS = 1.0


def _is_retryable(exc: Exception) -> bool:
    """True if *exc* represents a transient failure worth retrying."""
    if isinstance(exc, httpx.TimeoutException | httpx.TransportError):
        return True
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in _RETRYABLE_STATUS_CODES
    return False


class GemmaProvider(BaseLLM):
    """
    Gemma Cloud LLM provider.

    Lifecycle
    ---------
    1. Instantiate with a ``Settings`` object (injected).
    2. Call ``await provider.initialize()`` once at startup.
    3. Use ``await provider.generate(request)`` per inference call.
    4. Call ``await provider.health()`` from the /health endpoint.

    ``http_client`` is injectable so tests can supply an
    ``httpx.AsyncClient`` backed by a ``MockTransport`` instead of making
    real network calls.
    """

    def __init__(self, settings: Settings | None = None, http_client: httpx.AsyncClient | None = None) -> None:
        self._settings: Settings = settings or get_settings()
        self._initialised: bool = False
        self._model: str = self._settings.GEMMA_MODEL
        self._http_client: httpx.AsyncClient | None = http_client

    # ── BaseLLM interface ──────────────────────────────────────────────────

    def provider_name(self) -> str:
        return _PLACEHOLDER_PROVIDER

    async def initialize(self) -> None:
        """Validate configuration and prepare an HTTP client for live calls, if credentials are present."""
        if not self._settings.GEMMA_API_KEY:
            if self._settings.is_production:
                # validate_settings_or_raise() already rejected this before
                # app startup; if we somehow reach here, raise immediately
                # rather than silently serving placeholder text in production.
                raise RuntimeError(
                    "GEMMA_API_KEY is not set in production — refusing to start in placeholder mode. "
                    "Set a real Gemma Cloud API key via the GEMMA_API_KEY environment variable."
                )
            logger.warning(
                "gemma_provider.no_api_key",
                message="GEMMA_API_KEY is not set — running in placeholder mode",
                model=self._model,
            )
        elif self._http_client is None:
            self._http_client = httpx.AsyncClient(
                base_url=self._settings.GEMMA_API_BASE_URL,
                timeout=self._settings.GEMMA_TIMEOUT_SECONDS,
            )

        await asyncio.sleep(0)

        self._initialised = True
        logger.info(
            "gemma_provider.initialized",
            model=self._model,
            environment=self._settings.ENVIRONMENT,
            live=bool(self._settings.GEMMA_API_KEY),
            api_base_url=self._settings.GEMMA_API_BASE_URL if self._settings.GEMMA_API_KEY else None,
            timeout_seconds=self._settings.GEMMA_TIMEOUT_SECONDS if self._settings.GEMMA_API_KEY else None,
            max_retries=self._settings.GEMMA_MAX_RETRIES if self._settings.GEMMA_API_KEY else None,
        )

    async def generate(self, request: GenerateRequest) -> GenerateResponse:
        """
        Generate a completion for *request*.

        Placeholder mode (no API key) returns deterministic stub text in
        development. In production the app refuses to start without an API
        key (see ``initialize()``), so placeholder mode is never reached in
        a live deployment — but we guard here too as a safety net.
        Live mode calls Gemma Cloud with retries, raising ``RuntimeError``
        only after every retry attempt has been exhausted.
        """
        if not self._initialised:
            raise RuntimeError(
                "GemmaProvider.initialize() must be called before generate()"
            )

        if not self._settings.GEMMA_API_KEY:
            if self._settings.is_production:
                raise RuntimeError(
                    "GEMMA_API_KEY is not set — generate() must not be called in placeholder "
                    "mode in production. This is a deployment configuration error."
                )
            return self._placeholder_response(request)

        return await self._call_gemma_cloud(request)

    async def health(self) -> HealthStatus:
        """Return current provider health without raising exceptions."""
        if not self._initialised:
            return HealthStatus(
                provider=_PLACEHOLDER_PROVIDER,
                model=self._model,
                is_healthy=False,
                message="Provider not initialised",
            )

        api_key_present = bool(self._settings.GEMMA_API_KEY)

        return HealthStatus(
            provider=_PLACEHOLDER_PROVIDER,
            model=self._model,
            is_healthy=True,
            message=(
                "Placeholder mode — no live API call made"
                if not api_key_present
                else "Configured for live Gemma Cloud calls"
            ),
            details={
                "api_key_configured": api_key_present,
                "placeholder": not api_key_present,
            },
        )

    async def close(self) -> None:
        """
        Close the underlying HTTP client, if one was created (live mode
        only — placeholder mode never creates one). Called once during
        application shutdown; fixes the previously-disclosed gap where the
        client was never explicitly closed (see the pre-implementation
        deployment audit).
        """
        if self._http_client is not None:
            await self._http_client.aclose()
            self._http_client = None

    # ── Placeholder mode (unchanged from the original stub behaviour) ──────

    def _placeholder_response(self, request: GenerateRequest) -> GenerateResponse:
        logger.debug(
            "gemma_provider.generate.placeholder",
            prompt_length=len(request.prompt),
            max_tokens=request.max_tokens,
            temperature=request.temperature,
        )

        placeholder_text = (
            f"[PLACEHOLDER] Gemma response for prompt: "
            f'"{request.prompt[:80]}{"..." if len(request.prompt) > 80 else ""}"'
        )

        return GenerateResponse(
            text=placeholder_text,
            model=self._model,
            provider=_PLACEHOLDER_PROVIDER,
            prompt_tokens=len(request.prompt.split()),
            completion_tokens=len(placeholder_text.split()),
            finish_reason="stop",
            metadata={"placeholder": True},
        )

    # ── Live mode ──────────────────────────────────────────────────────────

    async def _call_gemma_cloud(self, request: GenerateRequest) -> GenerateResponse:
        assert self._http_client is not None  # guaranteed by initialize() when an API key is set

        payload = self._build_payload(request)
        last_exc: Exception | None = None

        for attempt in range(1, self._settings.GEMMA_MAX_RETRIES + 1):
            try:
                response = await self._http_client.post(
                    f"/v1beta/models/{self._model}:generateContent",
                    params={"key": self._settings.GEMMA_API_KEY},
                    json=payload,
                )
                response.raise_for_status()
                return self._parse_response(response.json())
            except (httpx.TimeoutException, httpx.HTTPStatusError, httpx.TransportError) as exc:
                last_exc = exc
                retryable = _is_retryable(exc)
                logger.warning(
                    "gemma_provider.generate.attempt_failed",
                    attempt=attempt,
                    max_retries=self._settings.GEMMA_MAX_RETRIES,
                    retryable=retryable,
                    error=str(exc),
                )
                if not retryable or attempt >= self._settings.GEMMA_MAX_RETRIES:
                    break
                await asyncio.sleep(_RETRY_BACKOFF_BASE_SECONDS * attempt)

        raise RuntimeError(
            f"Gemma Cloud request failed after {self._settings.GEMMA_MAX_RETRIES} attempt(s): {last_exc}"
        ) from last_exc

    def _build_payload(self, request: GenerateRequest) -> dict[str, Any]:
        generation_config: dict[str, Any] = {
            "maxOutputTokens": request.max_tokens,
            "temperature": request.temperature,
        }
        if request.stop_sequences:
            generation_config["stopSequences"] = request.stop_sequences
        if request.response_mime_type == "application/json":
            generation_config["responseMimeType"] = "application/json"

        return {
            "contents": [{"parts": [{"text": request.prompt}]}],
            "generationConfig": generation_config,
        }

    def _parse_response(self, data: dict[str, Any]) -> GenerateResponse:
        candidates = data.get("candidates") or []
        if not candidates:
            raise RuntimeError("Gemma Cloud returned no candidates.")

        parts = candidates[0].get("content", {}).get("parts", [])
        text = "".join(part.get("text", "") for part in parts)
        finish_reason = str(candidates[0].get("finishReason", "stop")).lower()
        usage = data.get("usageMetadata") or {}

        return GenerateResponse(
            text=text,
            model=self._model,
            provider=_PLACEHOLDER_PROVIDER,
            prompt_tokens=int(usage.get("promptTokenCount", 0)),
            completion_tokens=int(usage.get("candidatesTokenCount", 0)),
            finish_reason=finish_reason,
            metadata={"placeholder": False},
        )
