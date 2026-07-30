"""Exceptions raised by the user/refresh-token repositories."""

from __future__ import annotations


class UserNotFoundError(Exception):
    def __init__(self, identifier: str) -> None:
        super().__init__(f"User '{identifier}' not found.")


class DuplicateUserError(Exception):
    def __init__(self, email: str) -> None:
        super().__init__(f"A user with email '{email}' already exists.")
