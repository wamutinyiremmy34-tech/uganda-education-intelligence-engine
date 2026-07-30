# app.auth

JWT authentication and role-based authorization for the Uganda Education
Intelligence Engine backend.

```
Register/Login (email + password)
  │
  ▼
AuthService.authenticate()        — app.auth.security.password (bcrypt)
  │
  ▼
AuthService.issue_tokens()        — app.auth.security.jwt (PyJWT)
  │                                   access token (short-lived, stateless)
  │                                   refresh token (long-lived, tracked server-side by hash)
  ▼
BaseUserRepository / BaseRefreshTokenRepository
  │                                   SQLUserRepository / SQLRefreshTokenRepository (production)
  │                                   InMemoryUserRepository / InMemoryRefreshTokenRepository (tests)
  ▼
users / refresh_tokens tables (app.auth.models.orm, via app.db)
```

## Roles

`app.auth.models.enums.UserRole`: `student` < `teacher` < `administrator` <
`super_administrator` (weakest to strongest — see `ROLE_HIERARCHY`).
`app.api.dependencies.auth.require_roles(*roles)` builds a FastAPI
dependency that 403s unless the current user's role is in the given set;
`require_minimum_role(role)` is the "this role or higher" convenience most
routes actually want.

## Self-registration never grants elevated roles

`POST /api/v1/auth/register` (`app.api.v1.auth.routes`) always creates a
`STUDENT` account — the caller cannot choose their own role. This is a
deliberate fix for a gap identified in the pre-implementation deployment
audit: the previous (frontend-only, mocked) auth let a client fabricate a
session with `role: "admin"` client-side, with no server check at all. The
only way to promote a user now is `PATCH /api/v1/auth/users/{id}/role`,
itself gated to `super_administrator` only, or the startup bootstrap below.

## First Super Administrator

There is no database row to promote on a brand-new deployment, so
`app.auth.services.bootstrap.ensure_superadmin_exists()` runs once at
startup (`app/main.py`'s lifespan): if `SUPERADMIN_EMAIL`/
`SUPERADMIN_PASSWORD` are set and no super administrator exists yet, one is
created (or an existing user with that email is promoted). Idempotent —
safe to leave both env vars set across every future deploy.

## Refresh token rotation

Refresh tokens are JWTs (so `decode_token` is shared with access tokens),
but are also tracked server-side by the SHA-256 hash of the encoded token
(never the raw token) in `refresh_tokens`. `AuthService.refresh()` revokes
the presented refresh token and issues a brand new pair on every use — a
stolen-and-replayed refresh token stops working the moment its legitimate
owner uses it again, rather than staying valid until its long natural
expiry.

## Why SQLAlchemy is synchronous here — see `app/db/README.md`

This package's repository interfaces are plain `def` methods (not `async
def`), matching every other repository in this codebase.
