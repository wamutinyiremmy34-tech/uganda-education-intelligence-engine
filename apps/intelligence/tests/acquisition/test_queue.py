"""Tests for InMemoryJobQueue."""

from __future__ import annotations

from app.acquisition.queue.job_queue import InMemoryJobQueue


class TestInMemoryJobQueue:
    def test_is_empty_initially(self) -> None:
        queue = InMemoryJobQueue()
        assert queue.is_empty() is True
        assert queue.size() == 0

    def test_enqueue_then_dequeue_is_fifo(self) -> None:
        queue = InMemoryJobQueue()
        queue.enqueue("first")
        queue.enqueue("second")

        assert queue.dequeue() == "first"
        assert queue.dequeue() == "second"

    def test_dequeue_of_empty_queue_returns_none(self) -> None:
        assert InMemoryJobQueue().dequeue() is None

    def test_size_reflects_pending_items(self) -> None:
        queue = InMemoryJobQueue()
        queue.enqueue("a")
        queue.enqueue("b")

        assert queue.size() == 2
        queue.dequeue()
        assert queue.size() == 1
