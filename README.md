+# Uganda Education Intelligence Engine (UEIE)

A production-grade AI platform that delivers personalised, curriculum-aligned tutoring and assessment for Ugandan learners.

---

## Repository Structure

```
uganda-education-intelligence-engine/
│
├── apps/
│   ├── web/                          # Next.js student-facing web application
│   │   └── app/
│   │       ├── (marketing)/          # Public landing page (route group)
│   │       ├── (auth)/               # Login / register / forgot-password (mocked)
│   │       ├── dashboard/            # Learner dashboard
│   │       ├── tutor/                # AI tutor chat interface
│   │       ├── cbt/                  # Computer-based test: generate, take, auto-mark
│   │       ├── knowledge/            # Knowledge repository search
│   │       ├── admin/                # Curriculum document upload & processing status
│   │       └── settings/             # Account & preferences
│   │
│   └── intelligence/                 # FastAPI AI/ML service (Python)
│       ├── app/
│       │   ├── api/                  # HTTP route handlers, DI dependency providers
│       │   ├── ai/
│       │   │   ├── orchestrator/     # Multi-step AI workflow coordination
│       │   │   ├── skills/           # Tutor + CBT skills (BaseSkill implementations)
│       │   │   └── prompts/          # Prompt templates
│       │   ├── pipeline/             # Extraction/cleaning/detection stage primitives (PDF/DOCX/TXT/Markdown)
│       │   ├── acquisition/          # Knowledge Acquisition Platform — upload, dedupe, jobs, batch, statistics
│       │   ├── knowledge/            # Canonical Knowledge Object model, generator, repository
│       │   ├── quality/              # Quality scoring, gating, human review
│       │   ├── retrieval/            # Embeddings (SentenceTransformers) + ChromaDB + retrieval
│       │   ├── engine/               # LLM provider abstraction (Gemma Cloud, etc.)
│       │   ├── config/               # Settings (environment variables)
│       │   ├── core/                 # Error handling, cross-cutting concerns
│       │   └── utils/                # Utility helpers (logging, ...)
│       ├── scripts/                  # Operator CLI scripts, e.g. ingest_folder.py
│       └── tests/                    # Intelligence service tests
│
├── packages/
│   ├── ui/                           # Shared React component library
│   ├── eslint-config/                # Shared ESLint configurations
│   ├── typescript-config/            # Shared TypeScript configurations
│   └── shared/                       # Cross-package TypeScript types & utilities
│
├── datasets/
│   ├── raw/                          # Source documents (PDFs, scans, etc.)
│   ├── extracted/                    # Text extracted from raw sources
│   ├── cleaned/                      # Normalised, deduplicated text
│   ├── structured/                   # JSON/JSONL knowledge objects
│   ├── embeddings/                   # Precomputed vector embeddings
│   └── chroma/                       # ChromaDB persistent store
│
├── docs/
│   ├── architecture/                 # Architecture diagrams and overviews
│   ├── adr/                          # Architecture Decision Records
│   │   ├── 001-monorepo.md
│   │   ├── 002-nextjs.md
│   │   ├── 003-fastapi.md
│   │   ├── 004-rag.md
│   │   ├── 005-gemma-cloud.md
│   │   ├── 006-knowledge-objects.md
│   │   └── 007-ai-orchestrator.md
│   ├── api/                          # API reference documentation
│   └── prompts/                      # Prompt engineering notes
│
├── scripts/                          # Developer and CI utility scripts
│
├── .github/
│   └── workflows/
│       └── ci.yml                    # Test, lint, type-check, and build verification
│
├── turbo.json                        # Turborepo task pipeline configuration
├── pnpm-workspace.yaml               # pnpm workspace definition
├── .env.example                      # Root-level / orchestration environment reference
└── package.json                      # Root package manifest
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Web application | Next.js 16, React 19, TypeScript |
| Intelligence service | FastAPI, Python |
| Monorepo tooling | Turborepo, pnpm workspaces |
| Vector store | ChromaDB |
| Shared UI | `@repo/ui` React component library |
| Testing / quality | pytest, ruff, mypy (Python) · ESLint, tsc (TypeScript) |
| CI | GitHub Actions (`.github/workflows/ci.yml`) |

---

## Getting Started

Install all workspace dependencies:

```sh
pnpm install
```

Copy environment templates and fill in real values (never commit `.env`):

```sh
cp .env.example .env
cp apps/intelligence/.env.example apps/intelligence/.env
```

Start all apps in development mode:

```sh
pnpm dev
```

Start a specific app:

```sh
pnpm dev --filter=web
```

To run the full stack locally, start both apps in separate terminals — the
web app expects the intelligence service on `http://localhost:8000` by
default (override via `NEXT_PUBLIC_API_BASE_URL` in `apps/web/.env.local`,
see [`apps/web/README.md`](./apps/web/README.md)):

```sh
# terminal 1
cd apps/intelligence && uvicorn app.main:app --reload

# terminal 2
pnpm dev --filter=web
```

Build all apps and packages:

```sh
pnpm build
```

Every push and pull request runs the same checks locally available via
`pnpm lint`, `pnpm check-types`, and the intelligence service's `pytest` /
`ruff` / `mypy` — see [`.github/workflows/ci.yml`](./.github/workflows/ci.yml).

---

## Knowledge Acquisition Pipeline

Curriculum documents (PDF/DOCX/TXT/Markdown) become searchable knowledge
through `apps/intelligence/app/acquisition` — upload → validate →
extract → clean → detect curriculum metadata → generate Canonical
Knowledge Objects → duplicate-check → quality-score → store → embed →
index into ChromaDB. See
[`apps/intelligence/app/acquisition/README.md`](./apps/intelligence/app/acquisition/README.md)
for the full design.

Ingest a folder of documents from the command line and get a processing
report:

```sh
cd apps/intelligence
python scripts/ingest_folder.py /path/to/curriculum/docs
```

Or over HTTP, via `POST /api/v1/knowledge/upload` then
`POST /api/v1/knowledge/process` (see
[`apps/intelligence/app/api/v1/README.md`](./apps/intelligence/app/api/v1/README.md)
for the full route table) — both power the Admin page's document upload
UI in `apps/web`.

---

## Architecture Decision Records

Key design decisions are documented in [`docs/adr/`](./docs/adr/). Start with `001-monorepo.md` for an overview of the repository structure rationale.
