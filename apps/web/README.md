# Web

Next.js 16 (App Router) student-facing application for the Uganda Education
Intelligence Engine — the tutoring, CBT (computer-based testing), knowledge
search, and admin document-upload UI, backed by the `apps/intelligence`
FastAPI service.

---

## Current Status

The app is a working MVP. Every page below calls the real `apps/intelligence`
API (no mocked data, no placeholder pages) except authentication, which is
explicitly mocked client-side until a real `/auth/*` backend exists (see
`store/user-store.ts`).

```
app/
├── (marketing)/       # landing page: hero, features, curriculum, how-it-works, CTA
├── (auth)/
│   ├── login/          # mocked auth — see store/user-store.ts
│   ├── register/       # mocked auth
│   └── forgot-password/# mocked "reset link sent" flow
├── dashboard/          # learning session, recent questions, subjects, progress
├── tutor/               # ChatGPT-style tutor chat — calls POST /chat
├── cbt/                  # CBT setup, question player, auto-marked results
├── knowledge/           # knowledge repository search
├── admin/                # document upload + processing status
└── settings/             # account & preferences
```

Routes that depend on backend endpoints not yet implemented (knowledge
search, document upload/processing, repository statistics) render honest
"not yet available on the backend" states — detected via `ApiError.status
=== 501` — rather than fake data.

---

## Getting Started

From the repository root:

```sh
pnpm install
pnpm dev --filter=web
```

Or from this directory:

```sh
pnpm dev
```

Open [http://localhost:3000](http://localhost:3000).

### Connecting to the backend

The app talks to `apps/intelligence` over HTTP via the typed client in
[`lib/api-client.ts`](./lib/api-client.ts). Copy the env template and adjust
if your backend isn't on the default port:

```sh
cp .env.example .env.local
```

```sh
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
```

Start the backend in a separate terminal (see
[`apps/intelligence/README.md`](../intelligence/README.md)):

```sh
cd apps/intelligence
uvicorn app.main:app --reload
```

With both running, the golden path works end-to-end: pick a curriculum on
`/tutor`, ask a question, get a structured AI response; generate a CBT on
`/cbt`, answer it, get it auto-marked.

CORS is open by default on the backend in debug mode, so no extra
configuration is needed for local development.

## Scripts

| Script | Purpose |
|---|---|
| `pnpm dev` | Start the Next.js dev server on port 3000 |
| `pnpm build` | Production build |
| `pnpm test` | Run the Vitest suite once |
| `pnpm test:watch` | Run Vitest in watch mode |
| `pnpm lint` | ESLint via `@repo/eslint-config` |
| `pnpm check-types` | `next typegen` + `tsc --noEmit` |

## Stack

- **UI**: TailwindCSS v4, hand-written shadcn/ui ("new-york" style) components on Radix primitives
- **Data fetching**: TanStack React Query
- **Client state**: Zustand (`store/`), persisted to `localStorage` where relevant (user session, curriculum selection, conversation history, CBT history)
- **Forms**: React Hook Form + Zod
- **Markdown**: `react-markdown` + `remark-gfm` (tutor responses)
- **Theme**: `next-themes` (light/dark, class-based)
- **Testing**: Vitest + Testing Library + jsdom

## Shared packages

- `@repo/ui` — shared React components
- `@repo/eslint-config`, `@repo/typescript-config` — shared tooling config

## Learn more

- [Next.js Documentation](https://nextjs.org/docs)
- [UEIE root README](../../README.md) for the overall monorepo architecture
- [`apps/intelligence/app/ai/skills/cbt/README.md`](../intelligence/app/ai/skills/cbt/README.md) for why CBT questions are sourced from curated `AssessmentItem`s instead of LLM generation
