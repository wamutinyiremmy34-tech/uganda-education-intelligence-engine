"""
Auth v1 routes: POST /auth/register, /login, /refresh, /logout,
GET /auth/me, PATCH /auth/users/{id}/role.

Real, working routes backed by ``app.auth.services.auth_service.
AuthService`` (see ``app/api/dependencies/auth.py``) — this is the
replacement for the previous, entirely client-side-mocked frontend
authentication (see the pre-implementation deployment audit): every
credential check, token issuance/verification, and role assignment now
happens server-side, backed by the ``users``/``refresh_tokens`` tables.

``POST /register`` always creates a ``student`` — see
``AuthService.register``'s docstring for why. Promoting a user to
``teacher``/``administrator``/``super_administrator`` is
``PATCH /auth/users/{id}/role``, gated to ``super_administrator`` only.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.auth.models.enums import UserRole
from app.auth.repository.exceptions import UserNotFoundError
from app.auth.schemas.user import User
from app.auth.services.auth_service import AuthService, TokenPair
from app.auth.services.exceptions import (
    InactiveUserError,
    InvalidCredentialsError,
    InvalidRefreshTokenError,
    UserAlreadyExistsError,
)
from app.api.dependencies.auth import get_auth_service, get_current_user, require_minimum_role
from app.api.v1.responses import SuccessResponse
from app.api.v1.schemas.auth import (
    LoginRequest,
    LoginResponseData,
    LogoutRequest,
    MessageResponseData,
    RefreshRequest,
    RegisterRequest,
    RoleUpdateRequest,
    TokenResponseData,
    UserResponseData,
)
from app.config.settings import Settings, get_settings
from app.core.rate_limit import auth_limit, limiter

router = APIRouter(prefix="/auth", tags=["auth"])


def _to_user_data(user: User) -> UserResponseData:
    return UserResponseData(
        id=user.id,
        email=user.email,
        name=user.name,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


def _to_token_data(settings: Settings, tokens: TokenPair) -> TokenResponseData:
    return TokenResponseData(
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        token_type=tokens.token_type,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post(
    "/register",
    response_model=SuccessResponse[UserResponseData],
    status_code=status.HTTP_201_CREATED,
    summary="Register a new student account",
)
@limiter.limit(auth_limit)
async def register(
    request: Request,
    body: RegisterRequest,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> SuccessResponse[UserResponseData]:
    """Create a new account. Always creates a ``student`` — see the module docstring."""
    try:
        user = auth_service.register(email=body.email, name=body.name, password=body.password)
    except UserAlreadyExistsError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return SuccessResponse(data=_to_user_data(user))


@router.post(
    "/login",
    response_model=SuccessResponse[LoginResponseData],
    summary="Log in with email and password",
)
@limiter.limit(auth_limit)
async def login(
    request: Request,
    body: LoginRequest,
    settings: Annotated[Settings, Depends(get_settings)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> SuccessResponse[LoginResponseData]:
    """Authenticate and issue an access + refresh token pair."""
    try:
        user, tokens = auth_service.login(email=body.email, password=body.password)
    except InvalidCredentialsError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except InactiveUserError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return SuccessResponse(data=LoginResponseData(user=_to_user_data(user), tokens=_to_token_data(settings, tokens)))


@router.post(
    "/refresh",
    response_model=SuccessResponse[TokenResponseData],
    summary="Exchange a refresh token for a new access + refresh token pair",
)
@limiter.limit(auth_limit)
async def refresh(
    request: Request,
    body: RefreshRequest,
    settings: Annotated[Settings, Depends(get_settings)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> SuccessResponse[TokenResponseData]:
    """
    Rotate a refresh token. The presented token is revoked as part of this
    call (see ``AuthService.refresh``) — reusing it afterwards fails with
    401, even if it hasn't naturally expired yet.
    """
    try:
        tokens = auth_service.refresh(body.refresh_token)
    except InvalidRefreshTokenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    return SuccessResponse(data=_to_token_data(settings, tokens))


@router.post(
    "/logout",
    response_model=SuccessResponse[MessageResponseData],
    summary="Revoke a refresh token",
)
async def logout(
    body: LogoutRequest,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> SuccessResponse[MessageResponseData]:
    """
    Revoke one refresh token, ending that session. Idempotent — always
    returns success, even for an already-invalid token, so a client never
    needs to special-case "was I already logged out?".
    """
    auth_service.logout(body.refresh_token)
    return SuccessResponse(data=MessageResponseData(message="Logged out."))


@router.get(
    "/me",
    response_model=SuccessResponse[UserResponseData],
    summary="Get the current authenticated user",
)
async def me(current_user: Annotated[User, Depends(get_current_user)]) -> SuccessResponse[UserResponseData]:
    """Return the account tied to the presented access token."""
    return SuccessResponse(data=_to_user_data(current_user))


@router.patch(
    "/users/{id}/role",
    response_model=SuccessResponse[UserResponseData],
    summary="Change a user's role",
    dependencies=[Depends(require_minimum_role(UserRole.SUPER_ADMINISTRATOR))],
)
async def update_role(
    id: str,
    body: RoleUpdateRequest,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> SuccessResponse[UserResponseData]:
    """
    Promote or demote a user's role. ``super_administrator`` only — the
    only route in this service that can grant elevated privileges to an
    account after registration.
    """
    try:
        user = auth_service.set_role(id, body.role)
    except UserNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return SuccessResponse(data=_to_user_data(user))
