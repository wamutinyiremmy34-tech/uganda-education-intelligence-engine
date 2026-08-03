"""
FastAPI dependency providers for authentication and authorization:
``AuthService`` (backed by the SQL-backed user/refresh-token repositories),
``get_current_user`` (extracts + validates a Bearer access token), and
``require_roles``/``require_minimum_role`` (role-gate factories used to
protect privileged routes — see ``app.api.v1.knowledge.routes`` and
``app.api.v1.admin.routes``).

Unlike the other dependency providers in this package, the user/refresh-
token repositories and ``AuthService`` are *not* memoised as module-level
singletons — they wrap a per-request SQLAlchemy ``Session``
(``app.api.dependencies.db.get_db_session``), so a fresh instance per
request is both correct (avoids sharing a session across requests) and
cheap (no expensive resource to reuse, unlike the embedding model or LLM
client).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.auth.models.enums import UserRole, roles_at_or_above
from app.auth.repository.interfaces.repository import BaseRefreshTokenRepository, BaseUserRepository
from app.auth.repository.sql.repository import SQLRefreshTokenRepository, SQLUserRepository
from app.auth.schemas.user import User
from app.auth.services.auth_service import AuthService
from app.auth.services.exceptions import InvalidAccessTokenError
from app.api.dependencies.db import get_db_session
from app.config.settings import Settings, get_settings

_bearer_scheme = HTTPBearer(auto_error=False, description="A UEIE access token, issued by POST /api/v1/auth/login.")


def get_user_repository(session: Annotated[Session, Depends(get_db_session)]) -> BaseUserRepository:
    """FastAPI dependency: a ``SQLUserRepository`` bound to this request's session."""
    return SQLUserRepository(session)


def get_refresh_token_repository(
    session: Annotated[Session, Depends(get_db_session)],
) -> BaseRefreshTokenRepository:
    """FastAPI dependency: a ``SQLRefreshTokenRepository`` bound to this request's session."""
    return SQLRefreshTokenRepository(session)


def get_auth_service(
    settings: Annotated[Settings, Depends(get_settings)],
    user_repository: Annotated[BaseUserRepository, Depends(get_user_repository)],
    refresh_token_repository: Annotated[BaseRefreshTokenRepository, Depends(get_refresh_token_repository)],
) -> AuthService:
    """FastAPI dependency: an ``AuthService`` wired to this request's repositories."""
    return AuthService(settings, user_repository, refresh_token_repository)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> User:
    """
    FastAPI dependency: the authenticated user for this request.

    Raises a 401 (with a ``WWW-Authenticate: Bearer`` header, per RFC 6750)
    for a missing, malformed, expired, or otherwise invalid access token —
    or one belonging to a since-deactivated user.
    """
    _unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not authenticated.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise _unauthorized
    try:
        return auth_service.get_current_user(credentials.credentials)
    except InvalidAccessTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def require_roles(*allowed_roles: UserRole) -> Callable[[User], User]:
    """
    Build a FastAPI dependency that only lets through users whose role is
    one of *allowed_roles*; everyone else gets a 403.

    Usage::

        @router.post(..., dependencies=[Depends(require_roles(UserRole.ADMINISTRATOR, UserRole.SUPER_ADMINISTRATOR))])
    """

    def _dependency(current_user: Annotated[User, Depends(get_current_user)]) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action.",
            )
        return current_user

    return _dependency


def require_minimum_role(minimum: UserRole) -> Callable[[User], User]:
    """Build a FastAPI dependency requiring *minimum* role or higher (see ``app.auth.models.enums.ROLE_HIERARCHY``)."""
    return require_roles(*roles_at_or_above(minimum))
