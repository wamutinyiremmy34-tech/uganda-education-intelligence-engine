"""Tests for the approximate token counter."""

from __future__ import annotations

from app.ai.prompt_engine.validators.token_counter import count_tokens


class TestCountTokens:
    def test_empty_text_is_zero(self) -> None:
        assert count_tokens("") == 0

    def test_short_text_counts_at_least_one_token(self) -> None:
        assert count_tokens("hi") == 1

    def test_scales_roughly_with_length(self) -> None:
        short = count_tokens("a" * 40)
        long = count_tokens("a" * 400)
        assert long > short
        assert long == 100
        assert short == 10

    def test_is_deterministic(self) -> None:
        text = "The quick brown fox jumps over the lazy dog."
        assert count_tokens(text) == count_tokens(text)
