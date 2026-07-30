"""
app.api.v1 — the UEIE API v1 contract.

Aggregates every v1 feature router under a single, versioned
``/api/v1`` prefix. This package defines the *contract* only: request/
response schemas, standard envelopes, and route registration — every
route handler is a stub (see ``app/api/v1/_stubs.py``) except
``GET /admin/health``. No LLM is called, no tutoring/CBT/marking logic
exists, and no business logic runs anywhere in this package — see
``README.md``.

Usage (in ``app/main.py``)::

    from app.api.v1 import v1_router
    app.include_router(v1_router)
"""

from fastapi import APIRouter

from app.api.v1.admin import router as admin_router
from app.api.v1.auth import router as auth_router
from app.api.v1.chat import router as chat_router
from app.api.v1.evaluation import router as evaluation_router
from app.api.v1.knowledge import router as knowledge_router
from app.api.v1.search import router as search_router

v1_router = APIRouter(prefix="/api/v1")
v1_router.include_router(auth_router)
v1_router.include_router(chat_router)
v1_router.include_router(knowledge_router)
v1_router.include_router(search_router)
v1_router.include_router(evaluation_router)
v1_router.include_router(admin_router)

__all__ = ["v1_router"]
