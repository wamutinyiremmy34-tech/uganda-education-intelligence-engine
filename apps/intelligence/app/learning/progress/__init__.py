"""Learning Session progress tracking: repository interface + in-memory implementation."""

from __future__ import annotations

from app.learning.progress.memory import InMemoryProgressRepository
from app.learning.progress.repository import BaseProgressRepository

__all__ = ["BaseProgressRepository", "InMemoryProgressRepository"]
