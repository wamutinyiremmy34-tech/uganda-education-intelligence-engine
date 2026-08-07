"""
Import every ORM model in the service, purely for the side effect of
registering its table on ``app.db.base.Base.metadata``.

Used by:
  - ``migrations/env.py`` (Alembic's ``target_metadata``)
  - ``app.main``'s lifespan, for the dev-only ``Base.metadata.create_all()``
    convenience path (SQLite, never used against a real production database
    — see ``app/db/README.md``)

Deliberately not imported by ``app/db/base.py`` itself: that would make
``app.db`` (cross-cutting infrastructure) import every domain package,
which would then import ``app.db`` back — this module exists precisely to
break that cycle by living one layer above both.
"""

from __future__ import annotations

from app.acquisition.jobs.orm import AcquisitionJobORM
from app.ai.skills.cbt.services.orm import GeneratedCBTORM
from app.auth.models.orm import RefreshTokenORM, UserORM
from app.db.base import Base
from app.knowledge.bulk_import.history.orm import ImportJobORM

__all__ = ["Base", "UserORM", "RefreshTokenORM", "AcquisitionJobORM", "GeneratedCBTORM", "ImportJobORM"]
