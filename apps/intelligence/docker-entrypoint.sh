#!/bin/sh
# Production start command: stamp the current migration revision (safe to
# run even if the alembic_version table already exists), apply any pending
# migrations, then start uvicorn. Runs once per container start (not per
# worker) — Alembic migrations must never run concurrently from multiple
# processes/workers.
set -e

echo "[docker-entrypoint] Stamping current migration revision..."
alembic stamp head

echo "[docker-entrypoint] Running database migrations..."
alembic upgrade head

echo "[docker-entrypoint] Starting uvicorn (${WEB_CONCURRENCY:-2} workers)..."
exec uvicorn app.main:app \
    --host "${HOST:-0.0.0.0}" \
    --port "${PORT:-8000}" \
    --workers "${WEB_CONCURRENCY:-2}"
