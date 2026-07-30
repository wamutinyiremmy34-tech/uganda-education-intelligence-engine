"""Tests for app.auth.security.password — bcrypt hashing/verification."""

from __future__ import annotations

from app.auth.security.password import hash_password, verify_password


class TestHashPassword:
    def test_returns_a_string_different_from_the_input(self) -> None:
        hashed = hash_password("correct horse battery staple")
        assert hashed != "correct horse battery staple"

    def test_hashing_the_same_password_twice_gives_different_hashes(self) -> None:
        first = hash_password("same-password")
        second = hash_password("same-password")
        assert first != second  # different salts


class TestVerifyPassword:
    def test_correct_password_verifies(self) -> None:
        hashed = hash_password("my-secret-password")
        assert verify_password("my-secret-password", hashed) is True

    def test_incorrect_password_does_not_verify(self) -> None:
        hashed = hash_password("my-secret-password")
        assert verify_password("wrong-password", hashed) is False

    def test_malformed_hash_returns_false_not_an_exception(self) -> None:
        assert verify_password("anything", "not-a-real-bcrypt-hash") is False
