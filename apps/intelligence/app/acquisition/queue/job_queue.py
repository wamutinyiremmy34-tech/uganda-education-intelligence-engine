"""
BaseJobQueue — abstract contract for a FIFO queue of pending ingestion
work.

``InMemoryJobQueue`` is a plain in-process ``deque`` — no Celery, no
Redis, no async workers. A future milestone could implement
``BaseJobQueue`` against a real task broker without changing any caller,
since ``app.acquisition.services.AcquisitionService`` only depends on
this interface — see the package README.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections import deque


class BaseJobQueue(ABC):
    """Abstract contract for a FIFO queue of pending work items (paths to ingest, as strings)."""

    @abstractmethod
    def enqueue(self, item: str) -> None:
        """Add *item* to the back of the queue."""
        ...

    @abstractmethod
    def dequeue(self) -> str | None:
        """Remove and return the item at the front of the queue, or ``None`` if empty."""
        ...

    @abstractmethod
    def size(self) -> int:
        """Number of items currently queued."""
        ...

    @abstractmethod
    def is_empty(self) -> bool:
        """True if no items are queued."""
        ...


class InMemoryJobQueue(BaseJobQueue):
    """In-process FIFO queue backed by ``collections.deque``."""

    def __init__(self) -> None:
        self._items: deque[str] = deque()

    def enqueue(self, item: str) -> None:
        self._items.append(item)

    def dequeue(self) -> str | None:
        return self._items.popleft() if self._items else None

    def size(self) -> int:
        return len(self._items)

    def is_empty(self) -> bool:
        return not self._items
