"""Tests for LifecycleState and LifecycleStateMachine."""

from __future__ import annotations

import pytest

from app.acquisition.models.lifecycle import (
    InvalidTransitionError,
    LifecycleState,
    LifecycleStateMachine,
)

_LINEAR_ORDER = [
    LifecycleState.UPLOADED,
    LifecycleState.VALIDATED,
    LifecycleState.EXTRACTED,
    LifecycleState.CLEANED,
    LifecycleState.DETECTED,
    LifecycleState.GENERATED,
    LifecycleState.PENDING_REVIEW,
    LifecycleState.APPROVED,
]


class TestLifecycleStateHasElevenMembers:
    def test_exactly_eleven_states(self) -> None:
        assert len(list(LifecycleState)) == 11

    def test_no_rejected_state_exists(self) -> None:
        assert "rejected" not in {s.value for s in LifecycleState}


class TestLinearProgression:
    @pytest.mark.parametrize(
        ("current", "target"), list(zip(_LINEAR_ORDER, _LINEAR_ORDER[1:], strict=False))
    )
    def test_each_stage_can_advance_to_the_next(
        self, current: LifecycleState, target: LifecycleState
    ) -> None:
        assert LifecycleStateMachine.can_transition(current, target) is True
        assert LifecycleStateMachine.transition(current, target) == target

    def test_cannot_skip_a_stage(self) -> None:
        assert LifecycleStateMachine.can_transition(LifecycleState.UPLOADED, LifecycleState.EXTRACTED) is False

    def test_cannot_go_backwards(self) -> None:
        assert LifecycleStateMachine.can_transition(LifecycleState.CLEANED, LifecycleState.EXTRACTED) is False

    def test_invalid_transition_raises_with_both_states_named(self) -> None:
        with pytest.raises(InvalidTransitionError) as exc_info:
            LifecycleStateMachine.transition(LifecycleState.UPLOADED, LifecycleState.APPROVED)

        assert "uploaded" in str(exc_info.value)
        assert "approved" in str(exc_info.value)


class TestArchivalFromAnyLiveState:
    @pytest.mark.parametrize(
        "live_state",
        [LifecycleState.APPROVED, LifecycleState.EMBEDDED, LifecycleState.PUBLISHED],
    )
    def test_archived_is_reachable_from_every_live_state(self, live_state: LifecycleState) -> None:
        assert LifecycleStateMachine.can_transition(live_state, LifecycleState.ARCHIVED) is True

    def test_archived_has_no_outgoing_transitions(self) -> None:
        assert LifecycleStateMachine.can_transition(LifecycleState.ARCHIVED, LifecycleState.PUBLISHED) is False

    def test_pending_review_can_only_advance_to_approved(self) -> None:
        assert LifecycleStateMachine.can_transition(LifecycleState.PENDING_REVIEW, LifecycleState.APPROVED) is True
        assert LifecycleStateMachine.can_transition(LifecycleState.PENDING_REVIEW, LifecycleState.EMBEDDED) is False
