"""
FastAPI dependency providers for LLM and orchestrator objects.

Using FastAPI's ``Depends`` system ensures that:
  - A single LLM provider instance is reused across requests.
  - Tests can override providers without touching production code.
  - The orchestrator always receives a fully initialised provider.

Note: The ``get_orchestrator`` function below uses the engine-layer
``AIOrchestrator`` (``app.engine.orchestrator``) — a capability dispatcher
that calls an LLM directly. This is kept for backwards compatibility with
any code that uses it via FastAPI DI. The newer, richer planning-layer
orchestrator (``app.ai.orchestrator``) is wired in separately via
``app.api.dependencies.tutor.get_ai_orchestrator``, which is what the
real ``/chat`` and ``/cbt`` routes use.
"""

from typing import Annotated

from fastapi import Depends

from app.config.settings import LLMProvider, Settings, get_settings
from app.engine.llm.base import BaseLLM
from app.engine.llm.gemma import GemmaProvider
from app.engine.llm.huggingface import HuggingFaceProvider
from app.engine.orchestrator.orchestrator import AIOrchestrator
from app.utils.logging import get_logger

logger = get_logger(__name__)

# Module-level singleton — avoids the lru_cache hashability problem
# with Pydantic Settings objects.  Set once during application startup
# and reused for every request.
_llm_provider_instance: BaseLLM | None = None


def create_llm_provider(settings: Settings) -> BaseLLM:
    """
    Instantiate the correct LLM provider based on ``settings.LLM_PROVIDER``.

    New providers should be registered here as additional ``case`` branches.
    This function is called once at startup; the result is cached in the
    module-level ``_llm_provider_instance``.
    """
    match settings.LLM_PROVIDER:
        case LLMProvider.GEMMA:
            logger.info("llm_dependency.provider_selected", provider="gemma")
            return GemmaProvider(settings=settings)
        case LLMProvider.HUGGINGFACE:
            logger.info(
                "llm_dependency.provider_selected",
                provider="huggingface",
                model=settings.HF_MODEL,
            )
            return HuggingFaceProvider(settings=settings)
        case _:
            raise ValueError(
                f"Unsupported LLM provider: '{settings.LLM_PROVIDER}'. "
                "Supported values: gemma, huggingface. "
                "Add a case branch in app/api/dependencies/llm.py for others."
            )


def set_llm_provider(provider: BaseLLM) -> None:
    """
    Store the singleton provider instance.

    Called from ``app/main.py`` during the lifespan startup phase after
    ``provider.initialize()`` has completed.
    """
    global _llm_provider_instance
    _llm_provider_instance = provider


# ── FastAPI dependency functions ───────────────────────────────────────────────

def get_llm_provider(
    settings: Annotated[Settings, Depends(get_settings)],
) -> BaseLLM:
    """
    FastAPI dependency: returns the singleton LLM provider instance.

    The provider is initialised during application startup (see
    ``app/main.py`` lifespan handler). Raises ``RuntimeError`` if a
    request arrives before startup has completed.
    """
    if _llm_provider_instance is None:
        raise RuntimeError(
            "LLM provider has not been initialised. "
            "Ensure set_llm_provider() is called in the lifespan startup."
        )
    return _llm_provider_instance


def get_orchestrator(
    llm: Annotated[BaseLLM, Depends(get_llm_provider)],
) -> AIOrchestrator:
    """
    FastAPI dependency: returns an AIOrchestrator wired to the active provider.

    The orchestrator is stateless between requests so a new instance per
    request is intentional. The underlying LLM provider (and its HTTP
    client) is the long-lived singleton.
    """
    return AIOrchestrator(llm=llm)
