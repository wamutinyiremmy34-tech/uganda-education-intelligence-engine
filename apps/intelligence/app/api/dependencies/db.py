"""
FastAPI dependency providers for the relational database: the SQLAlchemy
engine/session-factory (lazy, process-lifetime singletons — same pattern as
every other dependency provider in this package, see
``app.api.dependencies.tutor``) and a per-request ``Session``.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config.settings import Settings, get_settings
from app.db.session import create_db_engine, create_session_factory

_engine_instance: Engine | None = None
_session_factory_instance: sessionmaker[Session] | None = None


def get_engine(settings: Annotated[Settings, Depends(get_settings)]) -> Engine:
    """FastAPI dependency: the process-lifetime SQLAlchemy engine, constructed once."""
    global _engine_instance
    if _engine_instance is None:
        _engine_instance = create_db_engine(settings)
    return _engine_instance


def get_session_factory(engine: Annotated[Engine, Depends(get_engine)]) -> sessionmaker[Session]:
    """FastAPI dependency: the process-lifetime session factory, constructed once."""
    global _session_factory_instance
    if _session_factory_instance is None:
        _session_factory_instance = create_session_factory(engine)
    return _session_factory_instance


def get_db_session(
    session_factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
) -> Iterator[Session]:
    """FastAPI dependency: a fresh ``Session`` per request — committed on success, rolled back on error, always closed."""
    session = session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
