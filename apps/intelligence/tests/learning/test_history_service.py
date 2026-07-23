"""Tests for ConversationHistoryService."""

from __future__ import annotations

from app.learning.history.service import ConversationHistoryService
from app.learning.models.models import ConversationRole, ConversationTurn, LearningSession


class TestConversationHistoryService:
    def test_append_turn_adds_to_history_without_mutating_the_original(self) -> None:
        service = ConversationHistoryService()
        session = LearningSession()
        turn = ConversationTurn(turn_index=0, role=ConversationRole.STUDENT, text="hi")

        updated = service.append_turn(session, turn)

        assert updated.history == [turn]
        assert session.history == []

    def test_get_history_returns_every_turn_in_order(self) -> None:
        service = ConversationHistoryService()
        session = LearningSession()
        first = ConversationTurn(turn_index=0, role=ConversationRole.STUDENT, text="q1")
        second = ConversationTurn(turn_index=1, role=ConversationRole.TUTOR, text="a1")
        session = service.append_turn(session, first)
        session = service.append_turn(session, second)

        assert service.get_history(session) == [first, second]

    def test_get_history_respects_limit(self) -> None:
        service = ConversationHistoryService()
        session = LearningSession()
        for i in range(5):
            session = service.append_turn(
                session, ConversationTurn(turn_index=i, role=ConversationRole.STUDENT, text=f"turn {i}")
            )

        limited = service.get_history(session, limit=2)

        assert [t.text for t in limited] == ["turn 3", "turn 4"]

    def test_next_turn_index_matches_history_length(self) -> None:
        service = ConversationHistoryService()
        session = LearningSession()

        assert service.next_turn_index(session) == 0

        session = service.append_turn(
            session, ConversationTurn(turn_index=0, role=ConversationRole.STUDENT, text="hi")
        )

        assert service.next_turn_index(session) == 1
