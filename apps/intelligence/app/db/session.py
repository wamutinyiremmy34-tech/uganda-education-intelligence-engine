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
    url = settings.DATABASE_URL
    is_sqlite = url.startswith("sqlite")
    is_sqlite_memory = is_sqlite and ":memory:" in url

    # Supabase (and many other managed PostgreSQL providers) give a plain
    # ``postgresql://`` URL. SQLAlchemy 2.x requires the dialect+driver
    # suffix ``postgresql+psycopg://`` to use the psycopg v3 driver. Fix it
    # automatically so neither the Railway env var nor the local .env file
    # needs to be hand-edited.
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg://", 1)
    elif url.startswith("postgresql://") and "+psycopg" not in url:
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)

    connect_args: dict[str, object] = {}
    engine_kwargs: dict[str, Any] = {"pool_pre_ping": True}

    if is_sqlite:
        # FastAPI dispatches sync dependency/route code onto a threadpool;
        # without this, SQLite raises on use from a thread other than the
        # one that opened the connection.
        connect_args["check_same_thread"] = False

    if is_sqlite_memory:
        engine_kwargs["poolclass"] = StaticPool
        engine_kwargs.pop("pool_pre_ping", None)

    return create_engine(url, echo=settings.DATABASE_ECHO, connect_args=connect_args, **engine_kwargs)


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
