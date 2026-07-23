"""Tests for SessionService — the full session lifecycle."""

from __future__ import annotations

import pytest

from app.knowledge.schemas.enums import SubjectArea
from app.learning.models.models import (
    ConversationRole,
    ConversationTurn,
    SessionContext,
    SessionStatus,
)
from app.learning.services.session_service import SessionService
from app.learning.sessions.exceptions import SessionNotFoundError


class TestSessionCreationAndRetrieval:
    def test_create_session_defaults_to_active(self) -> None:
        service = SessionService()

        session = service.create_session(student_id="s1")

        assert session.status == SessionStatus.ACTIVE
        assert session.student_id == "s1"

    def test_get_session_returns_the_created_session(self) -> None:
        service = SessionService()
        created = service.create_session(student_id="s1")

        assert service.get_session(created.session_id) == created

    def test_get_session_returns_none_for_unknown_id(self) -> None:
        assert SessionService().get_session("nope") is None

    def test_list_sessions_for_student(self) -> None:
        service = SessionService()
        mine = service.create_session(student_id="s1")
        service.create_session(student_id="s2")

        assert service.list_sessions_for_student("s1") == [mine]


class TestCurriculumMetadataAndTopicTracking:
    def test_update_context_replaces_the_whole_context(self) -> None:
        service = SessionService()
        session = service.create_session(student_id="s1")

        updated = service.update_context(
            session.session_id, SessionContext(subject_area=SubjectArea.MATHEMATICS)
        )

        assert updated.context.subject_area == SubjectArea.MATHEMATICS

    def test_set_current_topic_updates_only_the_topic_field(self) -> None:
        service = SessionService()
        session = service.create_session(
            student_id="s1", context=SessionContext(subject_area=SubjectArea.MATHEMATICS)
        )

        updated = service.set_current_topic(session.session_id, "T-003")

        assert updated.context.current_topic_code == "T-003"
        assert updated.context.subject_area == SubjectArea.MATHEMATICS

    def test_update_context_of_unknown_session_raises(self) -> None:
        with pytest.raises(SessionNotFoundError):
            SessionService().update_context("nope", SessionContext())


class TestConversationHistory:
    def test_append_turn_then_get_history(self) -> None:
        service = SessionService()
        session = service.create_session(student_id="s1")
        turn = ConversationTurn(turn_index=0, role=ConversationRole.STUDENT, text="What is a fraction?")

        service.append_turn(session.session_id, turn)

        assert service.get_history(session.session_id) == [turn]

    def test_get_history_of_unknown_session_raises(self) -> None:
        with pytest.raises(SessionNotFoundError):
            SessionService().get_history("nope")

    def test_history_persists_across_multiple_appends(self) -> None:
        service = SessionService()
        session = service.create_session(student_id="s1")

        service.append_turn(
            session.session_id, ConversationTurn(turn_index=0, role=ConversationRole.STUDENT, text="q1")
        )
        service.append_turn(
            session.session_id, ConversationTurn(turn_index=1, role=ConversationRole.TUTOR, text="a1")
        )

        history = service.get_history(session.session_id)
        assert [t.text for t in history] == ["q1", "a1"]


class TestLifecycle:
    def test_end_session_sets_status_and_ended_at(self) -> None:
        service = SessionService()
        session = service.create_session(student_id="s1")

        ended = service.end_session(session.session_id)

        assert ended.status == SessionStatus.COMPLETED
        assert ended.ended_at is not None

    def test_end_session_can_mark_abandoned(self) -> None:
        service = SessionService()
        session = service.create_session(student_id="s1")

        ended = service.end_session(session.session_id, status=SessionStatus.ABANDONED)

        assert ended.status == SessionStatus.ABANDONED

    def test_end_session_of_unknown_session_raises(self) -> None:
        with pytest.raises(SessionNotFoundError):
            SessionService().end_session("nope")


class TestProgress:
    def test_record_progress_reflects_current_topic_and_turn_count(self) -> None:
        service = SessionService()
        session = service.create_session(
            student_id="s1", context=SessionContext(current_topic_code="T-003")
        )
        service.append_turn(
            session.session_id, ConversationTurn(turn_index=0, role=ConversationRole.STUDENT, text="hi")
        )

        snapshot = service.record_progress(session.session_id, objective_codes_covered=["OBJ-001"])

        assert snapshot.topic_code == "T-003"
        assert snapshot.turns_completed == 1
        assert snapshot.objective_codes_covered == ["OBJ-001"]

    def test_latest_progress_returns_the_most_recent_snapshot(self) -> None:
        service = SessionService()
        session = service.create_session(student_id="s1")

        service.record_progress(session.session_id)
        second = service.record_progress(session.session_id, objective_codes_covered=["OBJ-002"])

        assert service.latest_progress(session.session_id) == second

    def test_record_progress_of_unknown_session_raises(self) -> None:
        with pytest.raises(SessionNotFoundError):
            SessionService().record_progress("nope")
