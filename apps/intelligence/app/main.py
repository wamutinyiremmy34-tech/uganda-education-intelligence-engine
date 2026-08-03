"""
Uganda Education Intelligence Engine — FastAPI application entry-point.

Startup sequence
----------------
1. configure_logging()          — structlog + stdlib root handler
2. Settings loaded (cached singleton)
3. validate_settings_or_raise() — refuses to start in production with an
                                   unsafe configuration (see app/config/validation.py)
4. Database engine created; dev/test convenience: tables created via
   ``Base.metadata.create_all()`` against the default local SQLite file
   (production always applies versioned Alembic migrations *before* this
   process starts — see docker-entrypoint.sh — and never uses create_all)
5. Superadmin bootstrap — see app/auth/services/bootstrap.py
6. LLM provider created and initialised
7. Provider stored in DI layer via set_llm_provider()
8. Routes mounted — /, /health, and every /api/v1/* router

Shutdown sequence
-----------------
1. LLM provider's HTTP client closed (see GemmaProvider.close())
2. Database engine disposed
3. Shutdown log event emitted
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.api.dependencies.llm import create_llm_provider, set_llm_provider
from app.api.routes import health, root
from app.api.v1 import v1_router
from app.api.v1.middleware import (
    ExceptionMiddleware,
    RequestIDMiddleware,
    RequestTimingMiddleware,
    SecurityHeadersMiddleware,
)
from app.auth.repository.sql.repository import SQLUserRepository
from app.auth.services.bootstrap import ensure_superadmin_exists
from app.config.settings import get_settings
from app.config.validation import validate_settings_or_raise
from app.core.errors import register_exception_handlers
from app.core.rate_limit import configure_limiter, limiter, rate_limit_exceeded_handler
from app.db.models import Base
from app.db.session import create_db_engine, create_session_factory, session_scope
from app.utils.logging import configure_logging, get_logger

# Configure logging before anything else so all subsequent loggers
# are correctly initialised.
configure_logging()
logger = get_logger(__name__)


# ── Lifespan ──────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Manage application startup and shutdown within a single async context.

    Startup
    -------
    - Log service identity and configuration.
    - Prepare the database (dev/test convenience only — see module docstring).
    - Ensure the first Super Administrator exists, if configured.
    - Instantiate and initialise the LLM provider.
    - Store it in the DI layer so route handlers can retrieve it.

    Shutdown
    --------
    - Close the LLM provider's HTTP client.
    - Dispose the database engine's connection pool.
    - Log clean shutdown event.
    """
    settings = get_settings()

    # ── STARTUP ───────────────────────────────────────────────────────────────
    logger.info(
        "service.startup",
        name=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        llm_provider=settings.LLM_PROVIDER,
        debug=settings.DEBUG,
    )

    engine = create_db_engine(settings)
    if settings.DATABASE_URL.startswith("sqlite"):
        # Dev-only convenience: SQLite has no Alembic history to maintain
        # locally. Production and any PostgreSQL-backed environment (even
        # local dev pointing at a real Postgres) must use Alembic migrations
        # exclusively — ``create_all`` has no versioning and can't be rolled
        # back. Run ``alembic upgrade head`` manually after connecting to a
        # new database.
        Base.metadata.create_all(engine)

    session_factory = create_session_factory(engine)
    with session_scope(session_factory) as session:
        ensure_superadmin_exists(settings, SQLUserRepository(session))

    # Create provider, initialise it, then register it in the DI singleton.
    llm = create_llm_provider(settings)
    await llm.initialize()
    set_llm_provider(llm)

    logger.info(
        "service.ready",
        provider=llm.provider_name(),
        model=settings.HF_MODEL if settings.LLM_PROVIDER == "huggingface" else settings.GEMMA_MODEL,
    )

    yield  # ← application runs here

    # ── SHUTDOWN ──────────────────────────────────────────────────────────────
    await llm.close()
    engine.dispose()
    logger.info(
        "service.shutdown",
        name=settings.APP_NAME,
        version=settings.APP_VERSION,
    )


# ── Application factory ───────────────────────────────────────────────────────

def create_app() -> FastAPI:
    """
    Construct and configure the FastAPI application.

    Keeping construction in a factory function makes it trivial to create
    isolated test instances without side-effects.
    """
    settings = get_settings()
    validate_settings_or_raise(settings)
    configure_limiter(enabled=settings.RATE_LIMIT_ENABLED)

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "AI-powered education intelligence platform for Ugandan learners. "
            "Provides curriculum-aligned tutoring, assessment, and knowledge retrieval."
        ),
        docs_url="/docs" if settings.is_debug else None,
        redoc_url="/redoc" if settings.is_debug else None,
        openapi_url="/openapi.json" if settings.is_debug else None,
        lifespan=lifespan,
    )

    # ── Rate limiting ────────────────────────────────────────────────────────
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)  # type: ignore[arg-type]
    app.add_middleware(SlowAPIMiddleware)

    # ── Middleware ─────────────────────────────────────────────────────────────
    # CORS: an explicit allow-list in every environment (never a wildcard —
    # this app always sends allow_credentials=True, and browsers reject
    # combining that with allow_origins=["*"] anyway). Development falls
    # back to the local Next.js dev server origins when unset; production
    # with no allow-list configured is rejected outright at startup by
    # validate_settings_or_raise() above, never silently served.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Starlette applies middleware in reverse of the order added — the last
    # one added here (ExceptionMiddleware) becomes outermost, so it can
    # catch anything raised by RequestTimingMiddleware/RequestIDMiddleware/
    # SecurityHeadersMiddleware themselves, not just route handlers (see
    # app/api/v1/middleware/exception.py).
    app.add_middleware(SecurityHeadersMiddleware, hsts_enabled=settings.is_production)
    app.add_middleware(RequestTimingMiddleware)
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(ExceptionMiddleware)

    # ── Error handling ───────────────────────────────────────────────────────
    # Every error response (validation, HTTP, or unhandled) shares one JSON
    # envelope — see app/core/errors.py.
    register_exception_handlers(app)

    # ── Routes ─────────────────────────────────────────────────────────────────
    app.include_router(root.router)
    app.include_router(health.router)
    app.include_router(v1_router)

    return app


# Module-level app instance consumed by uvicorn.
app = create_app()
