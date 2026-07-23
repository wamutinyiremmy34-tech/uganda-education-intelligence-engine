"""
BaseIntentRouter — abstract contract for determining an AIRequest's Intent.

No AI-based intent detection exists anywhere in this package.
``DeterministicIntentRouter`` (the only concrete implementation here)
resolves intent purely from an explicit request field, never by analysing
free-text content with a model. A future milestone may add a model-based
classifier as an alternative ``BaseIntentRouter`` implementation — nothing
elsewhere needs to change for that; ``AIOrchestrator`` depends on the
abstract interface, not this concrete class.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from app.ai.routing.enums import Intent

if TYPE_CHECKING:
    # Deferred: app.ai.models.models imports Intent from this package, so a
    # module-level import here would be circular. AIRequest is only ever
    # used as a type annotation in this file (PEP 563 / `from __future__
    # import annotations` keeps it lazy), so this is safe.
    from app.ai.models.models import AIRequest


class BaseIntentRouter(ABC):
    """Abstract base class for intent routers."""

    @abstractmethod
    def route(self, request: AIRequest) -> Intent:
        """Determine which ``Intent`` should handle *request*."""
        ...


class DeterministicIntentRouter(BaseIntentRouter):
    """
    Resolves ``Intent`` purely from ``AIRequest.requested_intent``.

    Resolution rule:
      1. If the caller already set ``requested_intent`` explicitly (e.g. a
         "Generate CBT" button was clicked), return it unchanged.
      2. Otherwise, return this router's configured ``default_intent``.

    There is no rule 3 — this router never inspects ``request.text``. Free
    text intent classification is explicitly out of scope for this
    milestone.
    """

    def __init__(self, default_intent: Intent = Intent.QUESTION_ANSWERING) -> None:
        self._default_intent = default_intent

    def route(self, request: AIRequest) -> Intent:
        if request.requested_intent is not None:
            return request.requested_intent
        return self._default_intent
