"""Tests for Learning Session models."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.knowledge.schemas.enums import SubjectArea
from app.learning.models.models import (
    ConversationRole,
    ConversationTurn,
    LearningSession,
    ProgressSnapshot,
    SessionContext,
    SessionStatus,
)


class TestSessionContext:
    def test_curriculum_filter_is_none_when_nothing_is_set(self) -> None:
        assert SessionContext().curriculum_filter is None

    def test_curriculum_filter_reflects_set_fields(self) -> None:
        context = SessionContext(subject_area=SubjectArea.MATHEMATICS, current_topic_code="T-003")

        filters = context.curriculum_filter

        assert filters is not None
        assert filters.subject_area == SubjectArea.MATHEMATICS
        assert filters.topic_code == "T-003"

    def test_defaults_to_no_objectives(self) -> None:
        assert SessionContext().objectives == []


class TestConversationTurn:
    def test_requires_non_blank_text(self) -> None:
        with pytest.raises(ValidationError):
            ConversationTurn(turn_index=0, role=ConversationRole.STUDENT, text="   ")

    def test_is_frozen(self) -> None:
        turn = ConversationTurn(turn_index=0, role=ConversationRole.STUDENT, text="hi")
        with pytest.raises(ValidationError):
            turn.text = "changed"  # type: ignore[misc]

    def test_negative_turn_index_is_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ConversationTurn(turn_index=-1, role=ConversationRole.STUDENT, text="hi")


class TestProgressSnapshot:
    def test_defaults(self) -> None:
        snapshot = ProgressSnapshot(session_id="s1")
        assert snapshot.objective_codes_covered == []
        assert snapshot.turns_completed == 0

    def test_is_frozen(self) -> None:
        snapshot = ProgressSnapshot(session_id="s1")
        with pytest.raises(ValidationError):
            snapshot.turns_completed = 5  # type: ignore[misc]


class TestLearningSession:
    def test_defaults_to_active_status_and_empty_history(self) -> None:
        session = LearningSession()
        assert session.status == SessionStatus.ACTIVE
        assert session.history == []
        assert session.ended_at is None

    def test_generates_a_unique_session_id_by_default(self) -> None:
        assert LearningSession().session_id != LearningSession().session_id
