"""
app.api.v1 — the UEIE API v1 contract.

Aggregates every v1 feature router under a single, versioned
``/api/v1`` prefix.

Real, working endpoints
-----------------------
- Auth:      POST /auth/register, /login, /refresh, /logout
             GET  /auth/me
             PATCH /auth/users/{id}/role
- Chat:      POST /chat       (tutor pipeline: Orchestrator → Retrieval → LLM)
             POST /questions  (single-turn Q&A, same pipeline, no conversation state)
             POST /revision   (revision summary, same pipeline)
             POST /cbt/generate (curriculum-sourced assessment items)
             POST /cbt/submit   (deterministic marking, no LLM)
- Search:    POST /search/semantic (embedding-based CKO search)
- Knowledge: POST /knowledge/upload, /process, /batch
             GET  /knowledge/jobs, /jobs/{id}
             POST /knowledge/jobs/{id}/retry
             GET  /knowledge/statistics
- Admin:     GET  /admin/health

Stub endpoints (501 Not Implemented — contract only)
----------------------------------------------------
- POST /chat/stream, /lesson
- POST /search (keyword/metadata search)
- POST /evaluation
- GET  /knowledge (CKO listing), /knowledge/{id}
- GET  /admin/statistics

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
