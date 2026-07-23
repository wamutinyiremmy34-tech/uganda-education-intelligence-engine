"""Tests for TutorResponseParser."""

from __future__ import annotations

import json

from app.ai.skills.tutor.services.response_parser import TutorResponseParser


class TestTutorResponseParser:
    def test_parses_the_expected_json_shape(self) -> None:
        raw = json.dumps(
            {
                "answer": "A fraction represents a part of a whole.",
                "key_points": ["numerator", "denominator"],
                "examples": ["1/2 is one half"],
                "practice_questions": ["What is 1/4 + 1/4?"],
                "learning_outcomes": ["Understand fractions"],
            }
        )

        parsed = TutorResponseParser().parse(raw)

        assert parsed.answer == "A fraction represents a part of a whole."
        assert parsed.key_points == ["numerator", "denominator"]
        assert parsed.examples == ["1/2 is one half"]
        assert parsed.practice_questions == ["What is 1/4 + 1/4?"]
        assert parsed.learning_outcomes == ["Understand fractions"]
        assert parsed.is_structured is True

    def test_falls_back_to_raw_text_on_invalid_json(self) -> None:
        raw = "this is not json at all"

        parsed = TutorResponseParser().parse(raw)

        assert parsed.answer == raw
        assert parsed.key_points == []
        assert parsed.is_structured is False

    def test_falls_back_when_json_is_not_an_object(self) -> None:
        raw = json.dumps(["a", "list", "not", "a", "dict"])

        parsed = TutorResponseParser().parse(raw)

        assert parsed.answer == raw
        assert parsed.is_structured is False

    def test_falls_back_when_answer_key_is_missing(self) -> None:
        raw = json.dumps({"key_points": ["a"]})

        parsed = TutorResponseParser().parse(raw)

        assert parsed.answer == raw
        assert parsed.is_structured is False

    def test_falls_back_when_answer_is_blank(self) -> None:
        raw = json.dumps({"answer": "   "})

        parsed = TutorResponseParser().parse(raw)

        assert parsed.answer == raw
        assert parsed.is_structured is False

    def test_ignores_non_string_list_items(self) -> None:
        raw = json.dumps({"answer": "ok", "key_points": ["valid", 42, None, "  ", "also valid"]})

        parsed = TutorResponseParser().parse(raw)

        assert parsed.key_points == ["valid", "also valid"]

    def test_missing_optional_fields_default_to_empty_lists(self) -> None:
        raw = json.dumps({"answer": "Just an answer, nothing else."})

        parsed = TutorResponseParser().parse(raw)

        assert parsed.key_points == []
        assert parsed.examples == []
        assert parsed.practice_questions == []
        assert parsed.learning_outcomes == []
        assert parsed.is_structured is True
