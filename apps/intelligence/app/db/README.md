# app.db

Cross-cutting SQLAlchemy infrastructure: the shared declarative `Base`
(`base.py`) every ORM model in the service inherits from, and engine/session
construction (`session.py`).

This package holds no domain logic and no repositories. Each domain package
owns its own ORM model and repository, exactly like the existing filesystem-
and memory-backed repositories elsewhere in this codebase:

| Domain | ORM model | SQL repository | In-memory repository (tests) |
|---|---|---|---|
| Users / refresh tokens | `app.auth.models.orm` | `app.auth.repository.sql.repository` | `app.auth.repository.memory.repository` |
| Acquisition jobs | `app.acquisition.jobs.orm` | `app.acquisition.jobs.sql` | `app.acquisition.jobs.memory.InMemoryJobRepository` |
| CBT answer keys | `app.ai.skills.cbt.services.orm` | `app.ai.skills.cbt.services.sql_repository` | `app.ai.skills.cbt.services.repository.InMemoryCBTRepository` |

`app.db.base.Base.metadata` is Alembic's `target_metadata` (see
`apps/intelligence/migrations/env.py`) — every ORM model above must be
imported somewhere on that import path (`app/db/base.py` does **not**
import them itself, to avoid a domain package importing infrastructure that
imports the domain package back; `migrations/env.py` imports all of them
explicitly instead).

## Why SQLAlchemy is synchronous here, not async

Every repository interface in this codebase (`KnowledgeRepository`,
`BaseJobRepository`, `BaseCBTRepository`, ...) defines plain `def` methods,
called synchronously from services that are themselves called
synchronously from `async def` route handlers (see e.g.
`app/api/v1/chat/routes.py::cbt_generate`, which calls
`cbt_service.generate(...)` with no `await`). A SQLAlchemy `AsyncSession`
would only make sense if every repository interface in the codebase became
`async def` — a breaking, cross-cutting API change this task explicitly
rules out ("do not redesign the system", "maintain existing APIs"). Using a
plain synchronous `Engine`/`Session` here keeps every new SQL-backed
repository a drop-in implementation of the exact same abstract base class
its in-memory/filesystem siblings already implement.

## Local development / tests

`DATABASE_URL` defaults to a local SQLite file (`sqlite:///./data/app.db`)
so the app boots with zero setup. Tests use an in-memory SQLite database
(`sqlite:///:memory:`) via the `db_session` fixture in `tests/conftest.py`.
Production **must** set `DATABASE_URL` to a real PostgreSQL URL — enforced
by `Settings.validate_for_production()` (see `app/config/validation.py`),
which refuses to start the app in production against SQLite.
