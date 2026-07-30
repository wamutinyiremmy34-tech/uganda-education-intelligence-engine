"""
Superadmin bootstrap — idempotently ensures exactly one Super Administrator
account exists, from ``Settings.SUPERADMIN_EMAIL``/``SUPERADMIN_PASSWORD``.

Called once from ``app.main``'s lifespan, after the database is reachable.
Safe to run on every startup: a no-op once any super administrator already
exists.
"""

from __future__ import annotations

from app.auth.models.enums import UserRole
from app.auth.repository.interfaces.repository import BaseUserRepository
from app.auth.security.password import hash_password
from app.config.settings import Settings
from app.utils.logging import get_logger

logger = get_logger(__name__)


def ensure_superadmin_exists(settings: Settings, user_repository: BaseUserRepository) -> None:
    """
    Create the first Super Administrator if configured and none exists yet.

    A no-op (with a log line explaining why) if ``SUPERADMIN_EMAIL``/
    ``SUPERADMIN_PASSWORD`` are unset, or if a super administrator already
    exists — safe to leave the env vars set permanently and call this on
    every deploy.
    """
    if not settings.SUPERADMIN_EMAIL or not settings.SUPERADMIN_PASSWORD:
        logger.info("auth.bootstrap.skipped", reason="SUPERADMIN_EMAIL/SUPERADMIN_PASSWORD not set")
        return

    if any(record.user.role == UserRole.SUPER_ADMINISTRATOR for record in user_repository.list()):
        logger.info("auth.bootstrap.skipped", reason="a super administrator already exists")
        return

    existing = user_repository.get_by_email(settings.SUPERADMIN_EMAIL)
    if existing is not None:
        user_repository.update_role(existing.user.id, UserRole.SUPER_ADMINISTRATOR)
        logger.info("auth.bootstrap.promoted_existing_user", user_id=existing.user.id)
        return

    record = user_repository.create(
        email=settings.SUPERADMIN_EMAIL,
        name="Super Administrator",
        hashed_password=hash_password(settings.SUPERADMIN_PASSWORD),
        role=UserRole.SUPER_ADMINISTRATOR,
    )
    logger.info("auth.bootstrap.created", user_id=record.user.id)
