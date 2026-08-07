# Intelligence Service

FastAPI-based AI service for the Uganda Education Intelligence Engine (UEIE).

---

## The end-to-end pipeline

Two pipelines meet in this service: **Knowledge Ingestion** (getting curriculum
documents in) and the **Tutor pipeline** (answering a student's question from
them). Both are real and working, not stubs.

### 1. Knowledge Ingestion — `app.acquisition`

```
Upload (PDF/DOCX/TXT)
  │
  ▼
Validation           — file size/format + duplicate detection (checksum)
  │
  ▼
Classification       — pre-extraction format/type hint from the filename
  │
  ▼
Extraction ┐
Cleaning    │ one call to app.pipeline.PipelineService
Curriculum  ┘ Detection
  │
  ▼
Knowledge Object Generation   — app.knowledge.generator.CKOGenerator
  │
  ▼
Quality Validation            — app.quality (extraction/classification/
  │                              metadata/overall scores + a pass/fail gate)
  ▼
Human Review                  — app.quality.review (approve/reject)
  │
  ▼
Repository                    — app.knowledge.repository (approve() step)
  │
  ▼
Embedding Generation + ChromaDB — app.retrieval, via RetrievalService.index_cko()
                                  (mark_embedded() step)
```

Entry point: `app.acquisition.services.AcquisitionService` —
`ingest_file()` / `ingest_files()` / `ingest_folder()`, then
`approve_job()` → `mark_embedded()`. See `app/acquisition/README.md` for
the full design (lifecycle states, batch processing, duplicate handling).

#### Bulk-importing already-generated JSON knowledge

Separate from the pipeline above: `app.knowledge.bulk_import` imports
thousands of already-structured CKO JSON files (single files, a folder, or
a ZIP archive) straight into the Knowledge Repository + ChromaDB, with no
extraction/generation step. `POST /api/v1/knowledge/import-json`
(`super_administrator`-only) handles small/medium ad-hoc imports;
`scripts/import_json_knowledge.py <path>` handles arbitrarily large ones
with no per-request cap. See `app/knowledge/bulk_import/README.md`.

```sh
curl -X POST http://localhost:8000/api/v1/knowledge/import-json \
  -H "Authorization: Bearer <super_admin_access_token>" \
  -F "files=@curriculum-ckos.zip"
```

```json
{
  "data": {
    "success": true,
    "total_files": 2000,
    "imported": 1985,
    "duplicates": 8,
    "invalid": 7,
    "embedding_failures": 0,
    "indexing_failures": 0,
    "database_failures": 0,
    "duration_seconds": 180.5,
    "average_processing_time_seconds": 0.09
  }
}
```

### 2. Tutor pipeline — `app.ai.skills.tutor`, exposed as `POST /api/v1/chat`

```
Student Question (ChatRequest)
  │
  ▼
AI Orchestrator (app.ai.orchestrator)     — deterministic intent/curriculum planning
  │
  ▼
Retrieval (app.retrieval)                 — embed the question, search ChromaDB,
  │                                          filter by subject/level/grade/curriculum
  ▼
Prompt Builder (app.ai.skills.tutor.prompts) — System Prompt + Curriculum Context +
  │                                          Retrieved Knowledge + Conversation
  │                                          History (if a session was given) +
  │                                          Student Question
  ▼
Gemma Cloud (app.engine.llm.gemma.GemmaProvider) — retries, timeout, structured
  │                                                 JSON output
  ▼
Structured Educational Response (TutorResponse)  — answer, key points, examples,
                                                    practice questions, learning
                                                    outcomes, confidence, metadata
```

Entry point: `app.ai.skills.tutor.services.tutor_service.TutorService.tutor()`.
See `app/ai/skills/tutor/README.md` for the full design.

---

## Architecture

```
Request
  │
  ▼
FastAPI (main.py)
  │  route → /                 identity
  │  route → /health            health check
  │  route → /api/v1/chat        real: the Tutor pipeline above
  │  route → /api/v1/admin/health real: service status
  │  route → everything else       still a contract-only 501 stub (see app/api/v1/README.md)
  │
  ▼
app.api.dependencies.tutor   — FastAPI DI: embedding model, ChromaDB,
  │                             Knowledge Repository, RetrievalService,
  │                             AIOrchestrator, TutorService (lazily
  │                             constructed and memoised — see that
  │                             module's docstring for why)
  ▼
app.ai.skills.tutor.TutorService  — the Tutor pipeline
```

### Key design decisions

| Concern | Approach |
|---|---|
| Configuration | Pydantic Settings — environment variables / `.env` file |
| Logging | structlog — JSON in production, console in development |
| LLM abstraction | `BaseLLM` ABC (`app/engine/llm/base.py`) — swap providers without touching callers |
| Dependency injection | FastAPI `Depends` everywhere — testable, no global state |
| Embeddings | SentenceTransformers, `BAAI/bge-small-en-v1.5` by default, wrapped in an LRU cache |
| Vector store | ChromaDB, persisted locally (`app/retrieval/vectorstore/chroma.py`) |
| Prompting | `app.ai.skills.tutor.prompts` (real content) + `app.ai.prompt_engine` (skill-agnostic architecture: registry, validators, token counting) |
| Error handling | Global exception handlers (`app/core/errors.py`) — every error response shares one `{"error": {"code", "message", "details"}}` envelope |

---

## Folder Structure

```
apps/intelligence/
│
├── app/
│   ├── api/
│   │   ├── dependencies/
│   │   │   ├── llm.py           # DI: get_llm_provider (Gemma singleton)
│   │   │   └── tutor.py         # DI: embeddings/ChromaDB/repository/retrieval/TutorService
│   │   ├── routes/               # GET /, GET /health
│   │   └── v1/                   # Versioned API contract — see app/api/v1/README.md
│   │       └── chat/routes.py    # POST /api/v1/chat — real; the rest are still 501 stubs
│   │
│   ├── ai/
│   │   ├── orchestrator/         # Deterministic intent/curriculum planning
│   │   ├── prompt_engine/        # Skill-agnostic prompt architecture
│   │   └── skills/tutor/         # TutorService — the real, working skill
│   │
│   ├── engine/llm/               # BaseLLM ABC + GemmaProvider (real HTTP + placeholder mode)
│   ├── retrieval/                # Embeddings (+ cache), ChromaDB, Retriever, RetrievalService
│   ├── knowledge/                # CKO schema, validators, generator, repository
│   ├── pipeline/                 # Document extraction/cleaning/curriculum detection
│   ├── acquisition/              # Knowledge Acquisition Platform — see its own README
│   ├── quality/                  # Quality scoring, gating, human review
│   ├── learning/                 # Learning sessions, conversation history, progress
│   ├── intelligence/             # Competency/Learning-Path/Recommendation engines, analytics
│   ├── domain/                   # Shared domain models/enums
│   │
│   ├── config/settings.py        # Pydantic Settings (see "Environment Variables" below)
│   ├── core/errors.py            # Global exception handlers + error envelope
│   ├── utils/logging.py          # structlog configuration
│   └── main.py                   # FastAPI app factory + lifespan + exception handler wiring
│
├── tests/                        # One directory per app/ package, mirroring its structure
├── .env.example
├── pyproject.toml
└── README.md                     # This file
```

Every package listed above has its own `README.md` with a full design
write-up (reuse decisions, what's deliberately deferred, test locations) —
this file is the orientation map, not a replacement for those.

---

## Prerequisites

| Tool | Version | Install |
|---|---|---|
| Python | ≥ 3.11 | [python.org](https://www.python.org/downloads/) |
| uv | latest | `pip install uv` or `curl -LsSf https://astral.sh/uv/install.sh \| sh` |

---

## Getting Started (local development)

### 1. Enter the service directory

```sh
cd apps/intelligence
```

### 2. Create and activate a virtual environment with uv

```sh
uv venv --python 3.11
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
```

### 3. Install dependencies

```sh
# Runtime only
uv pip install -e .

# Runtime + dev tools (pytest, ruff, mypy)
uv pip install -e ".[dev]"
```

### 4. Configure environment

```sh
cp .env.example .env
```

Leave `GEMMA_API_KEY` empty to run entirely in **placeholder mode** — no
network calls, deterministic stub tutor responses, everything else (embeddings,
ChromaDB, ingestion) fully real. Set a real key to enable live Gemma Cloud
calls. See "Environment Variables Reference" below.

### 5. Run the development server

```sh
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The embedding model and ChromaDB client are constructed lazily, on the
first request that needs them (e.g. the first call to `/api/v1/chat`) —
expect that specific request to take a few seconds longer than the rest
while the model loads; every subsequent request reuses it.

### 6. Try the tutor pipeline

```sh
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"text": "What is photosynthesis?", "subject_area": "science"}'
```

In placeholder mode you'll get back a real `TutorResponse` shape with
clearly-marked placeholder text as the answer (no curriculum content will
have been indexed yet either, unless you've ingested some — see
`app/acquisition/README.md` for `AcquisitionService.ingest_file()`).

---

## Running in production

### Deploying (Railway)

This service ships a `Dockerfile`, `.dockerignore`, `docker-entrypoint.sh`,
and `railway.json` (all in this directory). On Railway: create a service
from this repo, set its **Root Directory** to `apps/intelligence` (so
Railway finds `railway.json`/`Dockerfile` here instead of the repo root),
attach a **persistent volume** mounted at `/data` (matching the production
`CHROMA_PERSIST_DIRECTORY`/`KNOWLEDGE_REPOSITORY_DIRECTORY`/
`UPLOADS_DIRECTORY` defaults in `.env.production.example`), attach a
**PostgreSQL** database (Railway's own `DATABASE_URL` output var maps
directly), and set every variable documented in
[`.env.production.example`](./.env.production.example). `docker-entrypoint.sh`
runs `alembic upgrade head` before starting `uvicorn` on every deploy —
schema migrations are applied automatically, never as a separate manual
step. Railway's healthcheck (`railway.json`'s `healthcheckPath`) polls
root-level `GET /health`, not `GET /api/v1/admin/health` (the latter is
now authenticated — see `app/auth/README.md`).

### Configuration checklist

- **Every setting in [`.env.production.example`](./.env.production.example)
  marked REQUIRED must be set** — `app/config/validation.py`'s
  `validate_settings_or_raise()` refuses to start the app in production
  otherwise (a real `GEMMA_API_KEY`, `DATABASE_URL`, `SECRET_KEY`,
  `CORS_ALLOWED_ORIGINS`, and `DEBUG=false`), listing every problem found
  at once rather than failing repeatedly one fix at a time.
- **Point `CHROMA_PERSIST_DIRECTORY`, `KNOWLEDGE_REPOSITORY_DIRECTORY`, and
  `UPLOADS_DIRECTORY`** at a persistent volume — all three are plain
  local-disk paths (ChromaDB's embedded persistent client; one JSON file
  per CKO/upload), not external services, so they must survive container
  restarts/redeploys.
- **Set `SUPERADMIN_EMAIL`/`SUPERADMIN_PASSWORD`** once, before the first
  deploy — see `app/auth/README.md` for how the bootstrap works. Safe to
  leave both set across every future deploy.
- **Warm the embedding model before serving traffic**, if first-request
  latency matters for your deployment: the embedding provider is
  constructed lazily (see `app/api/dependencies/tutor.py`) to keep the
  test suite and cold local dev fast; a production entrypoint can call
  `POST /api/v1/chat` once against itself right after startup (or extend
  the lifespan handler) to pay that cost before accepting real traffic —
  not currently wired in, disclosed as a known gap.
- **`WEB_CONCURRENCY` workers** are started automatically by
  `docker-entrypoint.sh` (`uvicorn ... --workers ${WEB_CONCURRENCY:-2}`) —
  every heavy dependency (LLM provider, embedding model, Chroma client,
  the rate limiter's in-memory counters) is a per-process resource; state
  that matters across workers (users, refresh tokens, acquisition jobs,
  CBT answer keys) is database-backed, not in-process memory, specifically
  so it stays consistent under multiple workers. The rate limiter is the
  one exception still worth knowing about: it's in-memory per worker, so
  the *effective* ceiling under N workers is roughly N × the configured
  limit — see `app/core/rate_limit.py`'s module docstring.
- CI should run `pytest`, `ruff check .`, and `mypy app --strict` (see
  below).

---

## Running Tests

```sh
pytest
```

Coverage report is printed automatically. To generate an HTML report:

```sh
pytest --cov-report=html
open htmlcov/index.html
```

Tests involving the real embedding model (`SentenceTransformerEmbeddingProvider`)
take longer on first use (model weights load once per test session/process,
not per test — see `tests/retrieval/conftest.py`'s session-scoped fixture and
`app/api/dependencies/tutor.py`'s module docstring for why this matters for
test speed).

---

## Linting and Type Checking

```sh
# Lint + auto-fix
ruff check . --fix

# Type checking (can take several minutes on first run — it transitively
# imports torch/chromadb/sentence-transformers)
mypy app --strict
```

---

## Environment Variables Reference

| Variable | Default | Description |
|---|---|---|
| `APP_NAME` | `Uganda Education Intelligence Engine` | Service display name |
| `APP_VERSION` | `0.1.0` | Semantic version |
| `ENVIRONMENT` | `development` | `development` / `staging` / `production` / `test` |
| `DEBUG` | `false` | Enables auto-reload and API docs |
| `LLM_PROVIDER` | `gemma` | Active LLM backend |
| `GEMMA_API_KEY` | _(empty)_ | Empty = placeholder mode (no network calls); set a real key for live Gemma Cloud calls |
| `GEMMA_MODEL` | `gemma-2-9b-it` | Model identifier |
| `GEMMA_API_BASE_URL` | `https://generativelanguage.googleapis.com` | Gemma Cloud base URL — override if your endpoint differs |
| `GEMMA_TIMEOUT_SECONDS` | `30.0` | Per-request timeout for live calls |
| `GEMMA_MAX_RETRIES` | `3` | Retry attempts for transient failures (timeouts, 429, 5xx) |
| `EMBEDDING_MODEL_NAME` | `BAAI/bge-small-en-v1.5` | SentenceTransformers model for embeddings |
| `EMBEDDING_CACHE_SIZE` | `1024` | Max entries in the embedding LRU cache (query and document caches each get this many) |
| `CHROMA_PERSIST_DIRECTORY` | `./data/chroma` | Local path for ChromaDB's persistent client |
| `KNOWLEDGE_REPOSITORY_DIRECTORY` | `./data/knowledge` | Local path for the filesystem Knowledge Repository (one JSON file per CKO) |
| `MAX_IMPORT_FILES_PER_REQUEST` | `500` | Per-request file cap for `POST /knowledge/import-json`; larger imports use `scripts/import_json_knowledge.py` |
| `MAX_IMPORT_ZIP_UNCOMPRESSED_BYTES` | `524288000` (500 MB) | Total uncompressed size guard for a ZIP import |
| `MAX_IMPORT_FILE_UNCOMPRESSED_BYTES` | `5242880` (5 MB) | Per-entry size guard for a ZIP import |
| `MAX_IMPORT_ZIP_ENTRY_COUNT` | `20000` | Entry-count guard for a ZIP import |
| `IMPORT_EMBEDDING_BATCH_SIZE` | `100` | CKOs embedded/indexed per round-trip during a bulk JSON import |
| `LOG_LEVEL` | `INFO` | Logging verbosity |
| `HOST` | `0.0.0.0` | Bind address |
| `PORT` | `8000` | Bind port |

---

## Current Status

**Implemented, tested, and wired end to end:**

- Knowledge Ingestion: upload → validate → classify → extract/clean/detect
  → generate → score → review → repository → embed (`app/acquisition/`)
- Tutor pipeline: question → retrieve → prompt → Gemma Cloud → structured
  response, exposed as `POST /api/v1/chat` (`app/ai/skills/tutor/`,
  `app/api/v1/chat/`)
- Embeddings (SentenceTransformers + LRU cache), ChromaDB, curriculum-aware
  Retrieval (`app/retrieval/`)
- Bulk JSON Knowledge Import: `POST /api/v1/knowledge/import-json` and
  `scripts/import_json_knowledge.py` — already-generated CKO JSON (single
  files, folders, ZIP archives) straight into the Knowledge Repository +
  ChromaDB, bypassing document extraction (`app/knowledge/bulk_import/`)
- Gemma Cloud provider: real HTTP calls with retries/timeout/structured
  JSON output, or placeholder mode with no credentials (`app/engine/llm/gemma.py`)
- Global exception handling with a consistent JSON error envelope (`app/core/errors.py`)
- Competency/Learning-Path/Recommendation engines, Student Model, Analytics
  (`app/intelligence/`) — architecture in place, not yet wired to an API route

**Intentionally not implemented yet:**

- CBT (computer-based test) generation — `POST /api/v1/cbt/generate` remains
  a 501 stub; no `BaseSkill` exists for `Intent.CBT` yet
- Revision summaries, lesson plans, direct question answering — same status
  as CBT (stub routes, no skill implementation)
- Streaming chat responses (`POST /api/v1/chat/stream`)
- Authentication and authorisation
- Rate limiting
