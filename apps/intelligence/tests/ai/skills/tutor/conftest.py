"""
Shared fakes for Tutor Skill tests.

``FakeRetrievalProvider`` and ``FakeLLM`` are hand-written test doubles
(matching this codebase's established fake-class convention, e.g.
``tests/retrieval/conftest.py``'s ``FakeEmbeddingProvider``) rather than
``unittest.mock`` objects — both record every call they receive so tests
can assert the Tutor Skill genuinely calls retrieval and the LLM provider
rather than bypassing them.
"""

from __future__ import annotations

import pytest

from app.engine.llm.base import BaseLLM, GenerateRequest, GenerateResponse, HealthStatus
from app.retrieval.models.models import RetrievalQuery, RetrievalResult, RetrievedItem


class FakeRetrievalProvider:
    """Satisfies ``app.ai.skills.tutor.services.protocols.RetrievalProvider`` by structure."""

    def __init__(self, items: list[RetrievedItem] | None = None) -> None:
        self._items = items or []
        self.received_queries: list[RetrievalQuery] = []
        self.raise_error: Exception | None = None

    def retrieve(self, query: RetrievalQuery) -> RetrievalResult:
        self.received_queries.append(query)
        if self.raise_error is not None:
            raise self.raise_error
        return RetrievalResult(query_text=query.text, items=self._items, candidates_searched=len(self._items))


class FakeLLM(BaseLLM):
    """A configurable ``BaseLLM`` double — no real network/model calls."""

    def __init__(self, response_text: str = "fallback plain-text answer") -> None:
        self._response_text = response_text
        self.received_requests: list[GenerateRequest] = []
        self.raise_error: Exception | None = None

    def provider_name(self) -> str:
        return "fake"

    async def initialize(self) -> None:
        return None

    async def generate(self, request: GenerateRequest) -> GenerateResponse:
        self.received_requests.append(request)
        if self.raise_error is not None:
            raise self.raise_error
        return GenerateResponse(text=self._response_text, model="fake-model", provider="fake")

    async def health(self) -> HealthStatus:
        return HealthStatus(provider="fake", model="fake-model", is_healthy=True)


@pytest.fixture()
def fake_retrieval_provider() -> FakeRetrievalProvider:
    return FakeRetrievalProvider()


@pytest.fixture()
def fake_llm() -> FakeLLM:
    return FakeLLM()
