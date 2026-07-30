"""
Base — the shared SQLAlchemy declarative base every ORM model in this
codebase inherits from (``app.auth.models.orm``, ``app.acquisition.jobs.orm``,
``app.ai.skills.cbt.services.orm`` — see each package's models for the
concrete tables).

One shared ``MetaData`` (with an explicit naming convention for
constraints) so Alembic's ``target_metadata`` sees every table across every
domain package from a single import, and so autogenerate-produced
constraint names are deterministic and stable across environments.
"""

from __future__ import annotations

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# Explicit naming convention: without this, SQLAlchemy/Alembic generate
# unnamed or randomly-suffixed constraint names, which makes hand-written
# "ALTER/DROP CONSTRAINT" migrations fragile. This convention matches
# Alembic's own documented recommendation.
_NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Shared declarative base for every ORM model in the service."""

    metadata = MetaData(naming_convention=_NAMING_CONVENTION)
