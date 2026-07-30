"""UserRole — the four roles this service authorizes against, weakest to strongest."""

from __future__ import annotations

from enum import StrEnum


class UserRole(StrEnum):
    STUDENT = "student"
    TEACHER = "teacher"
    ADMINISTRATOR = "administrator"
    SUPER_ADMINISTRATOR = "super_administrator"


# Ordered weakest -> strongest, so `require_roles` (see
# app.api.dependencies.auth) can express "this role or higher" without every
# call site spelling out the full membership set.
ROLE_HIERARCHY: list[UserRole] = [
    UserRole.STUDENT,
    UserRole.TEACHER,
    UserRole.ADMINISTRATOR,
    UserRole.SUPER_ADMINISTRATOR,
]


def roles_at_or_above(minimum: UserRole) -> set[UserRole]:
    """Every role at or above *minimum* in the hierarchy."""
    index = ROLE_HIERARCHY.index(minimum)
    return set(ROLE_HIERARCHY[index:])
