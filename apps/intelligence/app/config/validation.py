"""
Fail-loud production configuration validation.

``Settings.validate_for_production()`` (see ``app/config/settings.py``) is a
pure function returning a list of problems. This module is the one place
that turns a non-empty problem list into a hard startup failure — called
once from ``app.main.create_app()``, before the app is allowed to serve
traffic.

Deliberately a plain ``RuntimeError``, not a silent log line: a
misconfigured production deploy (missing secret, open CORS, a fake LLM key)
should never come up "successfully" and quietly serve broken/insecure
traffic — it should refuse to start, with every problem listed at once so
an operator doesn't have to fix-and-redeploy repeatedly to discover them one
at a time.
"""

from __future__ import annotations

from app.config.settings import Settings
from app.utils.logging import get_logger

logger = get_logger(__name__)


class ProductionConfigurationError(RuntimeError):
    """Raised at startup when ``ENVIRONMENT=production`` but required configuration is missing or unsafe."""


def validate_settings_or_raise(settings: Settings) -> None:
    """
    Validate *settings* for production use; no-op outside production.

    Development and test environments keep every field's safe default
    (SQLite, placeholder LLM mode, permissive local CORS) precisely so
    contributors and CI never need production secrets to run the app or its
    test suite — see the module docstrings on ``Settings`` fields.
    """
    if not settings.is_production:
        return

    problems = settings.validate_for_production()
    if not problems:
        logger.info("config.validation.passed", environment=settings.ENVIRONMENT)
        return

    for problem in problems:
        logger.error("config.validation.failed", problem=problem)

    raise ProductionConfigurationError(
        "Refusing to start in production with an unsafe configuration:\n"
        + "\n".join(f"  - {problem}" for problem in problems)
    )
