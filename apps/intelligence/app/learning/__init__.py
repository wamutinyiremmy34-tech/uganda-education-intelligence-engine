"""
Learning Session management — session lifecycle, conversation history,
progress snapshots, and (interface-only) recommendations. See
``README.md`` for the full lifecycle and architecture.

No tutoring, CBT, or grading logic anywhere in this package.
"""

from __future__ import annotations

from app.learning.history.service import ConversationHistoryService
from app.learning.models.models import (
    ConversationRole,
    ConversationTurn,
    LearningObjective,
    LearningSession,
    ProgressSnapshot,
    SessionContext,
    SessionStatus,
)
from app.learning.progress.memory import InMemoryProgressRepository
from app.learning.progress.repository import BaseProgressRepository
from app.learning.recommendations.base import BaseRecommendationProvider
from app.learning.services.session_service import SessionService
from app.learning.sessions.exceptions import (
    DuplicateSessionError,
    LearningSessionError,
    SessionNotFoundError,
)
from app.learning.sessions.memory import InMemorySessionRepository
from app.learning.sessions.repository import BaseSessionRepository

__all__ = [
    "BaseProgressRepository",
    "BaseRecommendationProvider",
    "BaseSessionRepository",
    "ConversationHistoryService",
    "ConversationRole",
    "ConversationTurn",
    "DuplicateSessionError",
    "InMemoryProgressRepository",
    "InMemorySessionRepository",
    "LearningObjective",
    "LearningSession",
    "LearningSessionError",
    "ProgressSnapshot",
    "SessionContext",
    "SessionNotFoundError",
    "SessionService",
    "SessionStatus",
]
