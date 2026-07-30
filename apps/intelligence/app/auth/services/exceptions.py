"""Exceptions raised by AuthService — the boundary between raw repository/crypto errors and route-level HTTP translation."""

from __future__ import annotations


class InvalidCredentialsError(Exception):
    """
    Raised for a wrong email OR a wrong password.

    Deliberately the same exception (and message) for both cases — never
    reveals which part was wrong, which would let a caller enumerate
    registered email addresses one guess at a time.
    """

    def __init__(self) -> None:
        super().__init__("Invalid email or password.")


class InvalidAccessTokenError(Exception):
    """Raised when an access token is missing, malformed, expired, or belongs to an unknown/inactive user."""

    def __init__(self) -> None:
        super().__init__("Could not validate credentials.")


class InvalidRefreshTokenError(Exception):
    """Raised when a refresh token is missing, malformed, expired, already revoked, or belongs to an inactive user."""

    def __init__(self) -> None:
        super().__init__("Refresh token is invalid, expired, or has already been used.")


class UserAlreadyExistsError(Exception):
    def __init__(self, email: str) -> None:
        super().__init__(f"An account with email '{email}' already exists.")


class InactiveUserError(Exception):
    def __init__(self) -> None:
        super().__init__("This account has been deactivated.")
