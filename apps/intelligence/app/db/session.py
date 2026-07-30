"""
Engine + Session construction for the relational database.

Framework-agnostic on purpose — used both by the FastAPI dependency
provider (``app.api.dependencies.db.get_db_session``) and by non-request
code (the Alembic env, the superadmin bootstrap, tests) that needs a
session outside of a request.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config.settings import Settings


def create_db_engine(settings: Settings) -> Engine:
    """Build a new SQLAlchemy ``Engine`` for ``settings.DATABASE_URL``."""
    is_sqlite = settings.DATABASE_URL.startswith("sqlite")
    is_sqlite_memory = is_sqlite and ":memory:" in settings.DATABASE_URL

    connect_args: dict[str, object] = {}
    engine_kwargs: dict[str, Any] = {"pool_pre_ping": True}

    if is_sqlite:
        # FastAPI dispatches sync dependency/route code onto a threadpool;
        # without this, SQLite raises on use from a thread other than the
        # one that opened the connection.
        connect_args["check_same_thread"] = False

    if is_sqlite_memory:
        # SQLite's ":memory:" database is connection-scoped: by default,
        # each new connection gets its own empty database, so a table
        # created at startup (on one connection) would be invisible to a
        # request handled on another (SQLAlchemy's default SQLite pooling
        # is thread-scoped, and FastAPI's threadpool means different
        # requests routinely land on different threads). StaticPool forces
        # every checkout to reuse the exact same single connection, so the
        # whole process shares one consistent in-memory database — this is
        # what makes `sqlite:///:memory:` usable at all here (see
        # .env.test.example / tests/conftest.py).
        engine_kwargs["poolclass"] = StaticPool
        # pool_pre_ping is meaningless (and StaticPool doesn't support the
        # ping/reconnect cycle it implies) for a single, never-recycled
        # in-memory connection.
        engine_kwargs.pop("pool_pre_ping", None)

    return create_engine(settings.DATABASE_URL, echo=settings.DATABASE_ECHO, connect_args=connect_args, **engine_kwargs)


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Build a ``sessionmaker`` bound to *engine*."""
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@contextmanager
def session_scope(session_factory: sessionmaker[Session]) -> Iterator[Session]:
    """
    A transactional session for non-request code (the superadmin bootstrap,
    scripts, tests): commits on success, rolls back and re-raises on error,
    always closes. Request-scoped code should use
    ``app.api.dependencies.db.get_db_session`` instead, which follows the
    same commit/rollback/close contract via FastAPI's dependency lifecycle.
    """
    session = session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
