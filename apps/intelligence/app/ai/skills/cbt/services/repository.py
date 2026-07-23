"""
BaseCBTRepository — abstract contract for storing a generated test's full
answer key server-side between "generate" and "submit".

``GeneratedQuestion`` pairs a question id with the full ``AssessmentItem``
(correct answer, explanation included) it came from — never sent to the
client. ``CBTResponse``/``CBTQuestion`` (see ``models.py``) are the
answer-free shapes actually returned by ``generate()``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.knowledge.schemas.content import AssessmentItem


@dataclass(frozen=True)
class GeneratedQuestion:
    question_id: str
    cko_id: str
    item: AssessmentItem


@dataclass(frozen=True)
class GeneratedCBT:
    cbt_id: str
    questions: list[GeneratedQuestion]


class BaseCBTRepository(ABC):
    """Abstract repository for storing generated tests' answer keys."""

    @abstractmethod
    def save(self, cbt: GeneratedCBT) -> None:
        """Persist a newly generated test."""
        ...

    @abstractmethod
    def get_by_id(self, cbt_id: str) -> GeneratedCBT | None:
        """Return the generated test for *cbt_id*, or ``None`` if unknown."""
        ...


class InMemoryCBTRepository(BaseCBTRepository):
    """In-memory ``BaseCBTRepository`` backed by a plain ``dict``."""

    def __init__(self) -> None:
        self._store: dict[str, GeneratedCBT] = {}

    def save(self, cbt: GeneratedCBT) -> None:
        self._store[cbt.cbt_id] = cbt

    def get_by_id(self, cbt_id: str) -> GeneratedCBT | None:
        return self._store.get(cbt_id)
