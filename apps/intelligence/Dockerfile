# Uganda Education Intelligence Engine — Intelligence Service (FastAPI)
#
# Two-stage build: the builder stage does a real (non-editable) `uv pip
# install .` of the `app` package into a venv — `pyproject.toml`'s
# `[tool.hatch.build.targets.wheel] packages = ["app"]` makes this a proper
# installed package, importable via `app.main:app` from any working
# directory, not a path-relative editable install that would break once the
# builder stage's source tree isn't copied into the final image. The
# runtime stage only needs that venv, plus the few files that aren't part
# of the installed package: `alembic.ini`/`migrations/` (schema migrations)
# and `docker-entrypoint.sh` (runs them before starting uvicorn).
#
# Build context is this directory (`apps/intelligence`) — on Railway, set
# this service's "Root Directory" to `apps/intelligence` (see
# `railway.json` in this same directory).

FROM python:3.11-slim AS builder

RUN pip install --no-cache-dir uv==0.5.11

WORKDIR /build

COPY pyproject.toml uv.lock README.md ./
COPY app ./app

RUN uv venv /opt/venv \
    && . /opt/venv/bin/activate \
    && uv pip install --no-cache .

# ── Runtime ────────────────────────────────────────────────────────────────

FROM python:3.11-slim AS runtime

# libgomp1: required by torch (a sentence-transformers dependency) at import
# time on Debian-slim; everything else this service needs ships as
# self-contained manylinux wheels.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --uid 1000 appuser

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv
COPY alembic.ini ./
COPY migrations ./migrations
COPY docker-entrypoint.sh ./

RUN chmod +x docker-entrypoint.sh \
    && mkdir -p /data/chroma /data/knowledge /data/uploads \
    && chown -R appuser:appuser /app /data

USER appuser

EXPOSE 8000

# Railway's own healthcheck (see railway.json's healthcheckPath) is what
# actually gates deploys/restarts on this platform; this HEALTHCHECK
# instruction is for any other Docker-based host (docker-compose, plain
# `docker run`, ...) that relies on the image's own signal instead.
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('PORT','8000') + '/health', timeout=3)"

ENTRYPOINT ["./docker-entrypoint.sh"]
