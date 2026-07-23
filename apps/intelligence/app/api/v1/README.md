# API v1

> The versioned HTTP contract for UEIE. `POST /chat`, `POST /cbt/*`,
> `GET /admin/health`, and every `/knowledge/*` route except
> `GET /knowledge` and `GET /knowledge/{id}` are real; the rest are still
> stubs — see §3 for the full table.

---

## Table of Contents

1. [What this package is](#1-what-this-package-is)
2. [Standard response envelopes](#2-standard-response-envelopes)
3. [Routes](#3-routes)
4. [Middleware](#4-middleware)
5. [Error handling — how this relates to `app.core.errors`](#5-error-handling--how-this-relates-to-appcoreerrors)
6. [Package layout](#6-package-layout)
7. [OpenAPI](#7-openapi)
8. [Wiring in real behaviour later](#8-wiring-in-real-behaviour-later)
9. [Running the tests](#9-running-the-tests)

---

## 1. What this package is

Several routes are real. `GET /api/v1/admin/health` is infrastructure,
not business logic. `POST /api/v1/chat` routes through the real
`TutorService` (`app.ai.skills.tutor`): AI Orchestrator → Retrieval →
Prompt Engine → the configured LLM provider — see
`app/ai/skills/tutor/README.md`. `POST /api/v1/cbt/generate` and
`POST /api/v1/cbt/submit` route through `CBTService`
(`app.ai.skills.cbt`) — deterministic, LLM-free question selection from
curated `AssessmentItem`s, with answers withheld until submission — see
`app/ai/skills/cbt/README.md`.

Every `/knowledge/*` route except `GET /knowledge` and `GET /knowledge/{id}`
is real too, routing through `AcquisitionService`
(`app.acquisition`) — upload, the full pipeline (extract → clean →
detect → generate → quality-score → duplicate-check → store → embed →
index), job status/listing, retry, and aggregate statistics. See
`app/acquisition/README.md` for that flow in full, and
`app/api/dependencies/acquisition.py` for how its collaborators
(embedding model, ChromaDB, Knowledge Repository — the exact same
singletons `/chat` uses) are wired via FastAPI `Depends`.

Every other route below still raises `501 Not Implemented` via the shared
helper (`app/api/v1/_stubs.py::not_implemented`) — the *contract* (request
schemas, response schemas, route paths, HTTP methods, OpenAPI
documentation) exists for the whole v1 surface, but nothing behind those
routes has been wired up yet. See §8 for the disclosed, additive path a
future milestone will follow to wire each remaining stub up for real —
`/chat`, `/cbt/*`, and `/knowledge/*` are worked examples of that same
path.

---

## 2. Standard response envelopes

`app/api/v1/responses/responses.py` defines three generic envelopes every
v1 route uses:

```python
SuccessResponse[T]      # {"success": true, "data": T}
PaginationResponse[T]   # {"success": true, "data": [T, ...], "pagination": {...}}
ErrorResponse           # {"error": {"code", "message", "details"}}
```

`ErrorResponse` (and `ErrorDetail`) are **re-exported from
`app.core.errors`, not redefined**. That module's global exception
handlers are what actually produce every error response in this service —
reusing the same model guarantees the OpenAPI-documented error shape and
the real runtime shape can never drift apart. `PaginationMeta` carries
`page` / `page_size` / `total_items` / `total_pages` plus `has_next` /
`has_previous` convenience properties.

---

## 3. Routes

| Method | Path | Router | Behaviour |
|---|---|---|---|
| POST | `/api/v1/chat` | `chat/` | **real** — full Tutor Skill pipeline, returns a `TutorResponse` |
| POST | `/api/v1/chat/stream` | `chat/` | 501 |
| POST | `/api/v1/questions` | `chat/` | 501 |
| POST | `/api/v1/cbt/generate` | `chat/` | **real** — deterministic CBT generation from curated `AssessmentItem`s |
| POST | `/api/v1/cbt/submit` | `chat/` | **real** — server-side marking, answers/explanations revealed |
| POST | `/api/v1/revision` | `chat/` | 501 |
| POST | `/api/v1/lesson` | `chat/` | 501 |
| POST | `/api/v1/knowledge/upload` | `knowledge/` | **real** — persists a raw file, returns a `document_id` |
| POST | `/api/v1/knowledge/process` | `knowledge/` | **real** — full pipeline, auto-approves + embeds on a quality-gate pass |
| POST | `/api/v1/knowledge/batch` | `knowledge/` | **real** — `/process`, for several documents as one batch |
| GET | `/api/v1/knowledge/jobs` | `knowledge/` | **real** — list acquisition jobs, optional `?status=` filter |
| GET | `/api/v1/knowledge/jobs/{id}` | `knowledge/` | **real** — one job's status, generated CKOs, errors/warnings |
| POST | `/api/v1/knowledge/jobs/{id}/retry` | `knowledge/` | **real** — re-run a failed job's original upload as a new job |
| GET | `/api/v1/knowledge/statistics` | `knowledge/` | **real** — documents/CKOs/subjects/duplicates/quality/embedding/failures |
| GET | `/api/v1/knowledge` | `knowledge/` | 501 — listing *published* CKOs directly, distinct from the pipeline above |
| GET | `/api/v1/knowledge/{id}` | `knowledge/` | 501 |
| POST | `/api/v1/search` | `search/` | 501 |
| POST | `/api/v1/search/semantic` | `search/` | 501 |
| POST | `/api/v1/evaluation` | `evaluation/` | 501 |
| GET | `/api/v1/admin/health` | `admin/` | **real** — reports status/version/environment |
| GET | `/api/v1/admin/statistics` | `admin/` | 501 — superseded for acquisition purposes by `/knowledge/statistics` above |

`GET /admin/health` is deliberately the one exception: reporting service
status is infrastructure, not business logic, and mirrors the existing
root-level `GET /health`. It intentionally does **not** touch the LLM
provider at all (unlike the root endpoint), to stay unambiguously clear of
anything LLM-related for this milestone.

Every request/response schema lives in `schemas/` (one module per feature
area) and carries no computed defaults — every "answer", "summary", or
"score" field is just a typed placeholder shape, never populated by code
in this package.

---

## 4. Middleware

Three `starlette.middleware.base.BaseHTTPMiddleware` subclasses, mounted
on the whole app in `app/main.py` (ASGI middleware is inherently
app-wide — there is no way to scope it to just `/api/v1` without
conditional path-checking inside every `dispatch()`, which would have
made these three classes needlessly stateful for no benefit; the code
still lives under `app/api/v1/middleware/` per this milestone's directory
layout):

| Middleware | Adds | Purpose |
|---|---|---|
| `RequestIDMiddleware` | `X-Request-ID` response header | Honours a caller-supplied id, or generates one; exposed to route handlers via `request.state.request_id` |
| `RequestTimingMiddleware` | `X-Process-Time-Ms` response header | Wall-clock request duration |
| `ExceptionMiddleware` | — | Defense-in-depth catch-all (see §5) |

Registration order in `app/main.py` matters: Starlette applies middleware
in reverse of the order `add_middleware()` was called, so the **last**
one added becomes the **outermost** layer. `ExceptionMiddleware` is added
last so it wraps `RequestTimingMiddleware` and `RequestIDMiddleware` too,
not just route handlers.

---

## 5. Error handling — how this relates to `app.core.errors`

`app.core.errors.register_exception_handlers` (built in an earlier
milestone) already handles everything a route handler can raise —
validation errors, explicit `HTTPException`s (including every `501` this
package raises), and any unexpected exception — producing one consistent
JSON envelope for all of them.

`ExceptionMiddleware` exists for the one case those handlers structurally
cannot cover: FastAPI's exception-handler mechanism wraps the
routing/endpoint layer only, not other ASGI middleware sitting outside it.
If `RequestIDMiddleware` or `RequestTimingMiddleware` themselves raised,
no registered exception handler would ever see it — the exception would
propagate straight to the ASGI server as a bare, inconsistent 500.
`ExceptionMiddleware`'s response body intentionally matches
`app.core.errors.ErrorResponse` exactly, so a caller can never observe two
different error shapes depending on which layer happened to fail.

Verified directly (see `tests/api/v1/test_middleware.py` and the smoke
test run during development): `X-Request-ID` and `X-Process-Time-Ms`
headers are present on **every** response this app returns — 200, 404,
422, and 501 alike — because both middlewares sit inside
`ExceptionMiddleware` but outside FastAPI's routing layer.

---

## 6. Package layout

```
app/api/v1/
├── _stubs.py                  not_implemented() — shared by every stub route
├── README.md                  This file
├── __init__.py                 v1_router — aggregates every feature router under /api/v1
├── responses/responses.py      SuccessResponse, PaginationResponse, (re-exported) ErrorResponse
├── schemas/                     chat.py, knowledge.py, search.py, evaluation.py, admin.py
├── middleware/                  request_id.py, timing.py, exception.py
├── chat/routes.py                /chat, /chat/stream, /questions, /cbt/generate, /cbt/submit, /revision, /lesson
├── knowledge/routes.py            /knowledge/upload, /process, /batch, /jobs(/{id}), /jobs/{id}/retry, /statistics, /knowledge, /knowledge/{id}
├── search/routes.py                /search, /search/semantic
├── evaluation/routes.py             /evaluation
└── admin/routes.py                   /admin/health (real), /admin/statistics (501)
```

Tests live at `apps/intelligence/tests/api/v1/`, matching every other
subsystem built in this project and `pyproject.toml`'s
`testpaths = ["tests"]` — the same deliberate, disclosed choice made in
the Retrieval Layer and AI Orchestration READMEs.

---

## 7. OpenAPI

Every route declares a concrete `response_model` (a parametrized
`SuccessResponse[...]` or `PaginationResponse[...]`) and a `responses={501:
{"model": ErrorResponse, ...}}` entry, so `/docs` and `/openapi.json` show
the intended 200 shape *and* the documented 501 shape for every stub —
verified directly against `app.openapi()` in
`tests/api/v1/test_route_registration.py`.

---

## 8. Wiring in real behaviour later

Nothing in this contract needs to change shape for a future milestone to
make it real — each step below is additive. `/chat` (§1, §3) is a worked
example of exactly this pattern already applied:

1. ~~**Chat**~~ → done: builds a `TutorRequest`, calls the real
   `TutorService`. ~~**CBT**~~ → done: builds a `CBTRequest`/`CBTSubmission`,
   calls the real `CBTService`. **Questions/revision/lesson** remain:
   construct an `AIRequest`, call `OrchestrationService.plan()` (from
   `app.ai`), then execute the plan's named skill once a real `BaseSkill`
   implementation exists for that intent.
2. ~~**Knowledge upload/process**~~ → done: `POST /knowledge/upload`
   persists a file via a new `BaseUploadRegistry`; `POST /knowledge/process`
   (and `/batch`) call `AcquisitionService.ingest_file_auto`/
   `ingest_files_auto` — the full pipeline (upload → validate → classify →
   pipeline → generate → duplicate-check → score → auto-approve → repository →
   embed) — auto-advancing any job whose quality gate passes and leaving
   the rest for human review via the service's existing `approve_job`/
   `reject_job` methods (not yet exposed over HTTP — see `app/acquisition/README.md`).
3. **Knowledge list/detail, search** → query an injected
   `KnowledgeRepository` (`app.knowledge.repository`). (Distinct from the
   now-real `/knowledge/jobs*` routes, which report on acquisition *jobs*,
   not published CKOs directly.)
4. **Semantic search** → call `RetrievalService.retrieve()`
   (`app.retrieval`) — the same `RetrievalService` `/chat` already uses
   via `app.api.dependencies.tutor.get_retrieval_service`.
5. **Evaluation** → call a real `BaseScorer` implementation once one
   exists (`app.evaluation`).
6. **`/admin/statistics`** → superseded for acquisition-pipeline purposes
   by the now-real `GET /knowledge/statistics`
   (`app.acquisition.reports.statistics.AcquisitionStatisticsBuilder`);
   this stub remains for whatever broader, non-acquisition service
   statistics a future milestone defines.

---

## 9. Running the tests

```sh
cd apps/intelligence

pytest tests/api/v1/ -v
pytest tests/api/v1/ --cov=app/api/v1 --cov-report=term-missing
```
