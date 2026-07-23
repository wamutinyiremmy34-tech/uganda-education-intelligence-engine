"""
Tests for app.ai.routing — Intent enum, BaseIntentRouter contract, and
DeterministicIntentRouter's rules.
"""

from __future__ import annotations

import pytest

from app.ai.models.models import AIRequest
from app.ai.routing.enums import Intent
from app.ai.routing.router import BaseIntentRouter, DeterministicIntentRouter


class TestIntentEnum:
    def test_has_exactly_the_eight_required_intents(self) -> None:
        assert {member.value for member in Intent} == {
            "tutor",
            "cbt",
            "revision",
            "lesson_planning",
            "question_answering",
            "content_summarization",
            "marking",
            "curriculum_search",
        }


class TestBaseIntentRouter:
    def test_cannot_instantiate_directly(self) -> None:
        with pytest.raises(TypeError):
            BaseIntentRouter()  # type: ignore[abstract]


class TestDeterministicIntentRouter:
    def test_uses_explicit_requested_intent_when_set(self) -> None:
        router = DeterministicIntentRouter()
        request = AIRequest(text="Generate a test", requested_intent=Intent.CBT)

        assert router.route(request) == Intent.CBT

    def test_falls_back_to_default_intent_when_unset(self) -> None:
        router = DeterministicIntentRouter()
        request = AIRequest(text="Some question")

        assert router.route(request) == Intent.QUESTION_ANSWERING

    def test_default_intent_is_configurable(self) -> None:
        router = DeterministicIntentRouter(default_intent=Intent.TUTOR)
        request = AIRequest(text="Some question")

        assert router.route(request) == Intent.TUTOR

    def test_never_inspects_request_text(self) -> None:
        # Even text that strongly implies a different intent must not
        # change the outcome — this router is not a classifier.
        router = DeterministicIntentRouter(default_intent=Intent.QUESTION_ANSWERING)
        request = AIRequest(text="Please generate a CBT test on fractions")

        assert router.route(request) == Intent.QUESTION_ANSWERING

    @pytest.mark.parametrize("intent", list(Intent))
    def test_round_trips_every_intent(self, intent: Intent) -> None:
        router = DeterministicIntentRouter()
        request = AIRequest(text="x", requested_intent=intent)

        assert router.route(request) == intent
