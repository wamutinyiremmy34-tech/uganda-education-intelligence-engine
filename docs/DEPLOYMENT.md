# UEIE Production Deployment Guide

Uganda Education Intelligence Engine — complete deployment reference for
Railway (backend) and Vercel (frontend).

---

## Architecture overview

```
Browser
  ↓  HTTPS
Vercel (Next.js frontend)
  ↓  HTTPS/REST  NEXT_PUBLIC_API_BASE_URL
Railway (FastAPI backend)  ←→  PostgreSQL (Railway Plugin)
  ↓                              ↓ persistent volume required
ChromaDB (local PersistentClient)  /data/chroma
SentenceTransformer (BAAI/bge-small-en-v1.5, loaded at runtime)
  ↓
Google Generative Language API (Gemma Cloud)
```

---

## Prerequisites

| Tool | Minimum version |
|---|---|
| Railway CLI (`railway`) | 3.x |
| Vercel CLI (`vercel`) | 32.x |
| pnpm | 9.x |
| Node.js | 18.x |
| Python | 3.11 |

---

## Deployment order

Deploy in this exact order. The frontend needs the backend URL before its
build-time environment variables are baked in.

1. Railway — provision PostgreSQL plugin
2. Railway — deploy backend service
3. Vercel — deploy frontend (set `NEXT_PUBLIC_API_BASE_URL` to the Railway URL)

---

## Part 1 — Backend (Railway)

### 1.1 Create the project

```bash
railway login
railway init           # "Create new project" → name it "ueie"
```

### 1.2 Provision the PostgreSQL plugin

In the Railway dashboard, inside the "ueie" project:
- Click **+ New** → **Database** → **PostgreSQL**
- Railway injects `DATABASE_URL` automatically into services in the same project.

### 1.3 Add a persistent volume for ChromaDB and uploads

In the Railway dashboard, inside the backend service:
- **Settings** → **Volumes** → **Add Volume**
- Mount path: `/data`
- This single mount covers `/data/chroma`, `/data/knowledge`, and `/data/uploads`.

Without this volume, all indexed vectors and uploaded documents are lost on
every redeploy.

### 1.4 Set backend environment variables

In Railway → your service → **Variables**, set every variable below.
Variables already injected by Railway plugins (like `DATABASE_URL`) do not
need to be set manually.

```bash
# ── Required ──────────────────────────────────────────────────────────────────
ENVIRONMENT=production
DEBUG=false
SECRET_KEY=<output of: python -c "import secrets; print(secrets.token_urlsafe(48))">
DATABASE_URL=<auto-injected by Railway PostgreSQL plugin — do not override>
GEMMA_API_KEY=<your Google Generative Language API key>
CORS_ALLOWED_ORIGINS=https://<your-vercel-app>.vercel.app

# ── Superadmin bootstrap (set once, safe to leave in place) ──────────────────
SUPERADMIN_EMAIL=admin@yourdomain.com
SUPERADMIN_PASSWORD=<strong password>

# ── Storage paths (must match the /data volume mount) ────────────────────────
CHROMA_PERSIST_DIRECTORY=/data/chroma
KNOWLEDGE_REPOSITORY_DIRECTORY=/data/knowledge
UPLOADS_DIRECTORY=/data/uploads

# ── LLM ──────────────────────────────────────────────────────────────────────
LLM_PROVIDER=gemma
GEMMA_MODEL=gemma-2-9b-it
GEMMA_API_BASE_URL=https://generativelanguage.googleapis.com
GEMMA_TIMEOUT_SECONDS=30.0
GEMMA_MAX_RETRIES=3

# ── Server ────────────────────────────────────────────────────────────────────
HOST=0.0.0.0
PORT=8000
WEB_CONCURRENCY=2

# ── JWT ──────────────────────────────────────────────────────────────────────
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=30

# ── Rate limiting ─────────────────────────────────────────────────────────────
RATE_LIMIT_ENABLED=true
RATE_LIMIT_DEFAULT=100/minute
RATE_LIMIT_AUTH=5/minute
RATE_LIMIT_AI=20/minute
RATE_LIMIT_UPLOAD=10/minute

# ── Logging ───────────────────────────────────────────────────────────────────
LOG_LEVEL=INFO
```

### 1.5 Configure the Railway service root directory

In Railway → your service → **Settings** → **Build**:
- **Root Directory**: `apps/intelligence`
- **Builder**: Dockerfile (automatically detected from `railway.json`)

### 1.6 Deploy the backend

```bash
# From the repo root
railway link          # select the "ueie" project and service
railway up --service intelligence
```

Railway will:
1. Build the Docker image from `apps/intelligence/Dockerfile`
2. Run `alembic upgrade head` (database migrations)
3. Start `uvicorn app.main:app` with `WEB_CONCURRENCY` workers

### 1.7 Verify the backend

```bash
# Replace with your actual Railway public domain
BACKEND_URL=https://<your-service>.up.railway.app

# Health check
curl "$BACKEND_URL/health"
# Expected: {"status":"healthy","llm_healthy":true,"chroma_healthy":true,...}

# Auth smoke test
curl -X POST "$BACKEND_URL/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{"name":"Test User","email":"test@example.com","password":"Test1234!"}'
# Expected: 201 Created with user object
```

---

## Part 2 — Frontend (Vercel)

### 2.1 Import the project

```bash
# From apps/web
vercel link    # or import via vercel.com dashboard
```

Or via dashboard: **Add New Project** → Import your Git repo → select the
monorepo root.

### 2.2 Configure the Vercel project

In Vercel → Project → **Settings** → **General**:
- **Framework Preset**: Next.js (auto-detected)
- **Root Directory**: `apps/web`
- **Build Command**: `cd ../.. && pnpm build --filter=web`
  _(this is already set in `apps/web/vercel.json`)_
- **Install Command**: `cd ../.. && pnpm install --frozen-lockfile`
  _(already set in `apps/web/vercel.json`)_
- **Output Directory**: `.next`

### 2.3 Set frontend environment variables

In Vercel → Project → **Settings** → **Environment Variables**:

```bash
# Production + Preview + Development
NEXT_PUBLIC_API_BASE_URL=https://<your-railway-service>.up.railway.app/api/v1
NEXT_PUBLIC_APP_URL=https://<your-vercel-app>.vercel.app
```

`NEXT_PUBLIC_*` variables are inlined at build time. Every redeploy after
changing them requires a new build — Vercel does this automatically on push.

### 2.4 Update CORS on the backend

After the Vercel deployment completes, set the backend's `CORS_ALLOWED_ORIGINS`
to the actual Vercel URL (if you didn't know it before step 1.4):

```bash
railway variables set CORS_ALLOWED_ORIGINS="https://<your-app>.vercel.app"
railway redeploy --service intelligence
```

### 2.5 Deploy the frontend

```bash
vercel --prod
```

Or push to `main` — Vercel auto-deploys on every push to the production branch.

### 2.6 Verify the frontend

1. Open `https://<your-app>.vercel.app` — the landing page should load.
2. Navigate to `/register` — create an account.
3. Log in — should redirect to `/dashboard`.
4. Open DevTools → Network — confirm API calls go to the Railway backend and
   return `200 OK` (not `Failed to fetch` or CORS errors).
5. Hard-refresh the `/dashboard` page — should stay on the dashboard (token
   persisted in localStorage, refreshed silently).

---

## Part 3 — Generating a `SECRET_KEY`

Run this anywhere Python is available:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

The output is 64 ASCII characters — well above the 32-character minimum the
settings validator enforces. Set it as `SECRET_KEY` in Railway and never
commit it to version control.

---

## Part 4 — Getting a Gemma API key

The backend targets the Google Generative Language API (the same API that
serves Gemini/Gemma models):

1. Go to [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Create an API key
3. Set it as `GEMMA_API_KEY` in Railway

The key is passed as a query parameter (`?key=...`) to
`https://generativelanguage.googleapis.com/v1beta/models/gemma-2-9b-it:generateContent`.
Both the base URL and model are configurable via `GEMMA_API_BASE_URL` /
`GEMMA_MODEL` without a code change.

---

## Post-deployment verification checklist

Run these checks after every production deployment.

### Backend (Railway)

- [ ] `GET /health` returns `{"status":"healthy","llm_healthy":true,"chroma_healthy":true}`
- [ ] `GET /health` shows `"llm_mode":"live"` (not `"placeholder"`)
- [ ] `GET /api/v1/admin/health` returns `{"status":"healthy"}`
- [ ] `POST /api/v1/auth/register` with a new email returns `201`
- [ ] `POST /api/v1/auth/login` with those credentials returns tokens
- [ ] `GET /api/v1/auth/me` with the access token returns the user
- [ ] Railway logs show `"service.ready"` with `"live":true`
- [ ] Railway logs show `"chroma_vector_store.startup"` with the persist directory
- [ ] ChromaDB log shows either existing collections (volume intact) or "first start"
- [ ] Alembic migration log shows `"Running database migrations..."` without errors

### Frontend (Vercel)

- [ ] Landing page (`/`) loads without JavaScript errors in console
- [ ] `/login` renders the login form
- [ ] Login with the superadmin credentials succeeds and redirects to `/dashboard`
- [ ] `/dashboard` shows "Welcome back, [name]"
- [ ] Theme toggle works (light/dark/system)
- [ ] `/settings` → Log out → redirects to `/login`
- [ ] Hard refresh of `/dashboard` while logged in stays on `/dashboard`
- [ ] Browser DevTools → Network shows no CORS errors on API calls
- [ ] `NEXT_PUBLIC_API_BASE_URL` in the page source points to Railway (not localhost)

---

## Rollback considerations

### Backend rollback

Railway retains the previous successful deployment. To roll back:

```bash
railway rollback --service intelligence
```

Database migrations run forward only (`alembic upgrade head`). If a
migration introduced a breaking schema change, roll the migration back
separately before rolling back the service:

```bash
# Connect to the Railway PostgreSQL shell
railway connect postgresql
# Then:
alembic downgrade -1
```

### Frontend rollback

Vercel retains every deployment. To roll back:
1. Dashboard → Deployments → select the last good deployment
2. Click **Promote to Production**

No database or storage impact — the frontend is stateless.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `GET /health` returns 500 | `SECRET_KEY` empty or missing | Set `SECRET_KEY` in Railway variables |
| `"llm_mode":"placeholder"` in `/health` | `GEMMA_API_KEY` not set | Set `GEMMA_API_KEY`; note: production refuses to start without it |
| `"chroma_healthy":false` | `/data` volume not mounted | Add a persistent volume at `/data` in Railway |
| CORS error in browser | `CORS_ALLOWED_ORIGINS` missing/wrong | Set it to the exact Vercel URL, no trailing slash |
| 401 on every API call after login | `SECRET_KEY` changed between deploys | Set a stable `SECRET_KEY` — never let it be random in production |
| Login redirects back to `/login` | `NEXT_PUBLIC_API_BASE_URL` wrong | Check it points to Railway, includes `/api/v1`, no trailing slash |
| "Refusing to start in production" | Missing required env var | Check Railway logs for the specific `config.validation.failed` lines |
| Alembic migration fails on deploy | Database not provisioned | Add the Railway PostgreSQL plugin before deploying |

---

## Environment variable quick-reference

### Backend (Railway) — complete list

| Variable | Required | Default | Notes |
|---|---|---|---|
| `ENVIRONMENT` | Yes | `development` | Must be `production` |
| `DEBUG` | Yes | `false` | Must be `false` in production |
| `SECRET_KEY` | **Yes** | _(random, per-process)_ | Min 32 chars; generate with `secrets.token_urlsafe(48)` |
| `DATABASE_URL` | **Yes** | SQLite (dev only) | Injected by Railway PostgreSQL plugin |
| `GEMMA_API_KEY` | **Yes** | _(empty = placeholder)_ | Google AI Studio key |
| `CORS_ALLOWED_ORIGINS` | **Yes** | _(empty)_ | Exact Vercel URL(s), comma-separated |
| `SUPERADMIN_EMAIL` | Recommended | _(none)_ | Set once; safe to leave in place |
| `SUPERADMIN_PASSWORD` | Recommended | _(none)_ | Set once; safe to leave in place |
| `CHROMA_PERSIST_DIRECTORY` | Yes | `./data/chroma` | Must be `/data/chroma` on Railway with volume |
| `KNOWLEDGE_REPOSITORY_DIRECTORY` | Yes | `./data/knowledge` | Must be `/data/knowledge` on Railway with volume |
| `UPLOADS_DIRECTORY` | Yes | `./data/uploads` | Must be `/data/uploads` on Railway with volume |
| `GEMMA_MODEL` | No | `gemma-2-9b-it` | |
| `GEMMA_API_BASE_URL` | No | `https://generativelanguage.googleapis.com` | |
| `GEMMA_TIMEOUT_SECONDS` | No | `30.0` | |
| `GEMMA_MAX_RETRIES` | No | `3` | |
| `HOST` | No | `0.0.0.0` | |
| `PORT` | No | `8000` | |
| `WEB_CONCURRENCY` | No | `2` | uvicorn worker count |
| `JWT_ALGORITHM` | No | `HS256` | |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `30` | |
| `REFRESH_TOKEN_EXPIRE_DAYS` | No | `30` | |
| `LOG_LEVEL` | No | `INFO` | |
| `RATE_LIMIT_ENABLED` | No | `true` | |
| `RATE_LIMIT_DEFAULT` | No | `100/minute` | |
| `RATE_LIMIT_AUTH` | No | `5/minute` | |
| `RATE_LIMIT_AI` | No | `20/minute` | |
| `RATE_LIMIT_UPLOAD` | No | `10/minute` | |

### Frontend (Vercel) — complete list

| Variable | Required | Default | Notes |
|---|---|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | **Yes** | `http://localhost:8000/api/v1` | Full Railway URL including `/api/v1`, no trailing slash |
| `NEXT_PUBLIC_APP_URL` | No | `http://localhost:3000` | Used for og:url and canonical links |
