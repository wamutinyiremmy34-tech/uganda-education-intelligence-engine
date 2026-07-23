"""
Uganda Education Intelligence Engine — FastAPI application entry-point.

Startup sequence
----------------
1. configure_logging()          — structlog + stdlib root handler
2. Settings loaded (cached singleton)
3. LLM provider created and initialised
4. Provider stored in DI layer via set_llm_provider()
5. Routes mounted — /  and  /health

Shutdown sequence
-----------------
1. Shutdown log event emitted
2. (Future) graceful client teardown hooks here
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.dependencies.llm import create_llm_provider, set_llm_provider
from app.api.routes import health, root
from app.api.v1 import v1_router
from app.api.v1.middleware import ExceptionMiddleware, RequestIDMiddleware, RequestTimingMiddleware
from app.config.settings import get_settings
from app.core.errors import register_exception_handlers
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
    - Instantiate and initialise the LLM provider.
    - Store it in the DI layer so route handlers can retrieve it.

    Shutdown
    --------
    - Log clean shutdown event.
    - (Future) close database connections, flush telemetry, etc.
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

    # Create provider, initialise it, then register it in the DI singleton.
    llm = create_llm_provider(settings)
    await llm.initialize()
    set_llm_provider(llm)

    logger.info(
        "service.ready",
        provider=llm.provider_name(),
        model=settings.GEMMA_MODEL,
    )

    yield  # ← application runs here

    # ── SHUTDOWN ──────────────────────────────────────────────────────────────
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

    # ── Middleware ─────────────────────────────────────────────────────────────
    # CORS is intentionally open during development.
    # Restrict ``allow_origins`` before deploying to production.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.is_debug else [],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Starlette applies middleware in reverse of the order added — the last
    # one added here (ExceptionMiddleware) becomes outermost, so it can
    # catch anything raised by RequestTimingMiddleware/RequestIDMiddleware
    # themselves, not just route handlers (see app/api/v1/middleware/exception.py).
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
