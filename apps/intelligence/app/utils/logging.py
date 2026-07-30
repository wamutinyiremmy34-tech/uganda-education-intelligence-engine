"""
Structured logging configuration using structlog.

Provides a ``get_logger`` factory that returns a bound logger with consistent
processors for both local development (human-readable) and production (JSON).
"""

import logging
import sys
from typing import Any, cast

import structlog

from app.config.settings import get_settings

_configured = False


def configure_logging(force: bool = False) -> None:
    """
    Configure structlog and the stdlib logging root handler.

    Idempotent by default: subsequent calls are a no-op so importing
    ``app.main`` more than once in the same process (e.g. across test
    modules) does not silently clear handlers set up by an earlier call.
    Pass ``force=True`` to reconfigure anyway (e.g. after changing
    environment variables and clearing the settings cache).
    """
    global _configured
    if _configured and not force:
        return

    settings = get_settings()
    log_level = getattr(logging, settings.LOG_LEVEL.value, logging.INFO)

    shared_processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
    ]

    if settings.is_production or settings.is_staging:
        # Machine-readable JSON in production / staging — staging is meant
        # to mirror production's log pipeline (structured JSON a log
        # aggregator can parse), not development's human-readable console
        # output. Previously this checked ``ENVIRONMENT == PRODUCTION``
        # only, silently giving staging development-style logs despite this
        # comment already saying otherwise.
        renderer: Any = structlog.processors.JSONRenderer()
    else:
        # Pretty console output for local development
        renderer = structlog.dev.ConsoleRenderer(colors=True)

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=shared_processors,
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(log_level)

    _configured = True


def get_logger(name: str) -> structlog.BoundLogger:
    """
    Return a structlog BoundLogger bound to the given name.

    Usage::

        logger = get_logger(__name__)
        logger.info("event_name", key="value")
    """
    return cast(structlog.BoundLogger, structlog.get_logger(name))
