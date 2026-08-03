# AI Tutor API — Frontend Integration Reference

> **Audience:** Next.js frontend engineers connecting `apps/web` to the
> `apps/intelligence` FastAPI backend.
>
> **Base URL (local dev):** `http://localhost:8000`
> **Base URL (production):** set `NEXT_PUBLIC_API_URL` in `apps/web/.env`.
>
> **OpenAPI / Swagger UI:** `http://localhost:8000/docs`
> **OpenAPI JSON:** `http://localhost:8000/openapi.json`

---

## Contents

1. [Common conventions](#1-common-conventions)
2. [Authentication](#2-authentication)
3. [Tutor chat — `POST /api/v1/chat`](#3-tutor-chat)
4. [Direct questions — `POST /api/v1/questions`](#4-direct-questions)
5. [Revision summaries — `POST /api/v1/revision`](#5-revision-summaries)
6. [Response models in detail](#6-response-models-in-detail)
7. [Error responses](#7-error-responses)
8. [Enum reference](#8-enum-reference)
9. [Rate limiting](#9-rate-limiting)
10. [Not-yet-implemented endpoints (501)](#10-not-yet-implemented-endpoints)
11. [Recommended frontend patterns](#11-recommended-frontend-patterns)

---

## 1. Common conventions

### Envelope

Every response — success or error — uses the same top-level JSON
structure so callers never need to inspect `Content-Type` or status
code before deciding which shape to parse.

**Success:**
```json
{
  "success": true,
  "data": { ... }
}
```

**Error:**
```json
{
  "error": {
    "code": "http_422",
    "message": "Request validation failed.",
    "details": [ ... ]
  }
}
```

`success` and `error` are mutually exclusive — a response body will
never contain both keys.

### Content-Type

All requests must set `Content-Type: application/json`.
All responses return `Content-Type: application/json`.

### Field naming

Snake_case throughout (`subject_area`, `grade_or_year`, not camelCase).
Frontend clients must serialise/deserialise accordingly.

---

## 2. Authentication

### Current state

The tutor endpoints (`/chat`, `/questions`, `/revision`) currently do
**not** require authentication. They accept an `Authorization: Bearer
<token>` header but will not reject requests that omit it.

> **Action required (frontend):** Always include the Bearer token from
> the user's session in every tutor request. Even though the backend
> does not enforce it today, the auth requirement will be enforced in a
> future release without a breaking schema change. Sending the header
> now means the frontend needs no update when enforcement is switched on.

### How to obtain a token

```
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "student@example.com",
  "password": "password123"
}
```

**Response** (inside `data`):
```json
{
  "user": { "id": "...", "email": "...", "role": "student", ... },
  "tokens": {
    "access_token": "eyJ...",
    "refresh_token": "eyJ...",
    "token_type": "bearer",
    "expires_in": 1800
  }
}
```

### Sending the token

```http
Authorization: Bearer eyJ...
```

### Token refresh

```
POST /api/v1/auth/refresh
Content-Type: application/json

{ "refresh_token": "<refresh_token>" }
```

Returns a new `tokens` object. The old refresh token is immediately
revoked — store the new one.

---

## 3. Tutor chat

```
POST /api/v1/chat
```

Runs the full AI pipeline: orchestrator → ChromaDB retrieval → Qwen3
LLM → structured response. Use this for multi-turn conversation
(supply `conversation_id` to link turns) and for the main tutor UI.

### Request body

| Field | Type | Required | Description |
|---|---|---|---|
| `text` | `string` (min 1 char) | **Yes** | The student's question or message. Whitespace-only is rejected (422). |
| `student_id` | `string \| null` | No | Opaque student identifier — passed through for logging. |
| `conversation_id` | `string \| null` | No | Continue an existing conversation thread. Echoed back in the response. Omit to start a new thread. |
| `subject_area` | `SubjectArea \| null` | No | Narrows retrieval to one subject. Required when `topic_code` is set. |
| `topic_code` | `string \| null` | No | Narrows retrieval to one topic within the subject. |
| `grade_or_year` | `string \| null` | No | e.g. `"P5"`, `"S2"`. Influences prompt grading language. |
| `education_level` | `EducationLevel \| null` | No | e.g. `"primary"`, `"lower_secondary"`. |
| `curriculum_version_id` | `string \| null` | No | e.g. `"ncdc-2020"`. |

**Minimal valid request:**
```json
{ "text": "What is photosynthesis?" }
```

**Full request:**
```json
{
  "text": "Explain how plants make food",
  "student_id": "stu-001",
  "conversation_id": "conv-abc-123",
  "subject_area": "biology",
  "grade_or_year": "S2",
  "education_level": "lower_secondary"
}
```

### Response — HTTP 200

```json
{
  "success": true,
  "data": {
    "answer": "Photosynthesis is the process by which green plants use sunlight...",
    "key_points": [
      "Requires sunlight, water, and CO₂",
      "Produces glucose and oxygen"
    ],
    "examples": [
      "A leaf placed in sunlight produces oxygen bubbles."
    ],
    "practice_questions": [
      "Write the overall equation for photosynthesis.",
      "Name the organelle where photosynthesis occurs."
    ],
    "learning_outcomes": [
      "Explain the process of photosynthesis in green plants."
    ],
    "confidence": 0.87,
    "request_id": "065f5f8c-a30b-4aba-9ac4-711342f63358",
    "conversation_id": "conv-abc-123",
    "sources": [
      {
        "cko_id": "cko-bio-s2-photosynthesis",
        "subject": "biology",
        "topic": "Photosynthesis",
        "grade": "S2",
        "score": 0.912,
        "text_preview": "Photosynthesis is the process by which green plants..."
      }
    ],
    "metadata": {
      "request_id": "065f5f8c-a30b-4aba-9ac4-711342f63358",
      "intent": "tutor",
      "skill_name": "tutor_skill",
      "prompt_template_id": "tutor.v1",
      "retrieved_count": 1,
      "source_cko_ids": ["cko-bio-s2-photosynthesis"],
      "llm_provider": "huggingface",
      "llm_model": "Qwen/Qwen3-8B-Instruct",
      "llm_finish_reason": "stop",
      "prompt_tokens_estimated": 412,
      "prompt_tokens_actual": null,
      "completion_tokens_actual": null,
      "prompt_preview": "You are a patient, encouraging tutor...",
      "rubric_code": "tutor-response-v1",
      "rubric_score": 87.0,
      "response_is_structured": true,
      "session_id": null
    }
  }
}
```

### Field-by-field guide

| Field | When to use |
|---|---|
| `answer` | Primary text to display in the chat bubble. Always present. |
| `key_points` | Render as a bullet list below the answer. May be empty. |
| `examples` | Render in a collapsible "See an example" section. May be empty. |
| `practice_questions` | Render as "Try this next" prompts. May be empty. |
| `learning_outcomes` | Show in an expandable "What you'll learn" footer. May be empty. |
| `confidence` | `0.0–1.0`. Display a confidence indicator if `< 0.4` (answer may be unsupported by retrieved content). |
| `request_id` | Log alongside any user-reported bug. Send in support tickets. |
| `conversation_id` | Store in React state; pass back as `conversation_id` in the next request. |
| `sources` | Render a collapsible "Sources" panel. `score` is a relevance signal (higher = more relevant). Empty when no curriculum documents are indexed. |
| `metadata` | Debug panel / developer tools only. Not for user-facing UI. |

---

## 4. Direct questions

```
POST /api/v1/questions
```

Same full AI pipeline as `/chat`. Use for single-turn Q&A that is not
part of a conversation thread (e.g. "quick answer" mode, search-driven
questions). `conversation_id` is always `null` in the response.

### Request body

Same fields as `/chat` minus `student_id` and `conversation_id`.

| Field | Type | Required |
|---|---|---|
| `text` | `string` (min 1) | **Yes** |
| `subject_area` | `SubjectArea \| null` | No |
| `topic_code` | `string \| null` | No |
| `grade_or_year` | `string \| null` | No |
| `education_level` | `EducationLevel \| null` | No |
| `curriculum_version_id` | `string \| null` | No |

### Response — HTTP 200

Same shape as `/chat`. `conversation_id` is always `null`.

---

## 5. Revision summaries

```
POST /api/v1/revision
```

Generates a comprehensive curriculum-grounded revision summary for a
subject/topic. Use for "Revise this topic" features.

### Request body

| Field | Type | Required | Notes |
|---|---|---|---|
| `subject_area` | `SubjectArea` | **Yes** | Cannot be omitted. |
| `text` | `string` | No | Specific aspect to revise. Leave blank to revise the whole topic/subject. |
| `topic_code` | `string \| null` | No | Narrows to one topic. |
| `grade_or_year` | `string \| null` | No | |
| `education_level` | `EducationLevel \| null` | No | |
| `curriculum_version_id` | `string \| null` | No | |

**Minimal valid request:**
```json
{ "subject_area": "biology" }
```

**Topic-specific request:**
```json
{
  "subject_area": "chemistry",
  "topic_code": "T-BONDING",
  "grade_or_year": "S3",
  "education_level": "lower_secondary"
}
```

### Response — HTTP 200

Same shape as `/chat`. `conversation_id` is always `null`.

---

## 6. Response models in detail

### `CurriculumSourceData`

One curriculum chunk used to ground the answer. Render these in a
"Sources" or "Based on" panel.

```typescript
interface CurriculumSourceData {
  cko_id: string;         // Canonical Knowledge Object ID
  subject: string;        // e.g. "biology"
  topic: string;          // e.g. "Photosynthesis"
  grade: string;          // e.g. "S2"
  score: number;          // Retrieval similarity 0.0–1.0
  text_preview: string;   // First ~200 chars of matched content
}
```

`sources` is empty (`[]`) when:
- No curriculum documents have been ingested yet (fresh deployment)
- The question had no close semantic match in the knowledge store
- The retrieval service returned an error that was handled gracefully

An empty `sources` does not mean the answer is wrong — the LLM may
still produce a useful response from its training knowledge, but the
`confidence` score will be lower (no grounding).

### `TutorMetadata`

Debug and observability fields. Not for user-facing UI.

```typescript
interface TutorMetadata {
  request_id: string;
  intent: string;                   // always "tutor"
  skill_name: string;               // always "tutor_skill"
  prompt_template_id: string | null;

  // Retrieval
  retrieved_count: number;          // 0 = empty knowledge store
  source_cko_ids: string[];         // same IDs as top-level sources

  // LLM
  llm_provider: string;             // "huggingface" | "gemma"
  llm_model: string;                // e.g. "Qwen/Qwen3-8B-Instruct"
  llm_finish_reason: string | null; // "stop" when complete
  prompt_tokens_estimated: number;
  prompt_tokens_actual: number | null;
  completion_tokens_actual: number | null;
  prompt_preview: string;           // First 500 chars — debug only

  // Quality
  rubric_code: string;              // "tutor-response-v1"
  rubric_score: number;             // 0–100 raw evaluator score
  response_is_structured: boolean;  // false = LLM returned plain text

  // Session
  session_id: string | null;
}
```

**`response_is_structured: false`** — The LLM returned plain prose
instead of the expected JSON. The `answer` field still contains the
raw text, but `key_points`, `examples`, etc. will be empty. Show the
answer as-is; consider surfacing a subtle "unstructured response"
indicator in developer mode.

---

## 7. Error responses

Every error uses the same envelope. The `success` key is absent.

```json
{
  "error": {
    "code": "http_422",
    "message": "Request validation failed.",
    "details": [
      {
        "type": "missing",
        "loc": ["body", "text"],
        "msg": "Field required",
        "input": null
      }
    ]
  }
}
```

### Status codes

| Code | `error.code` | When |
|---|---|---|
| `400` | `http_400` | Business rule violated (e.g. `topic_code` without `subject_area`). |
| `401` | `http_401` | Missing or invalid Bearer token (auth endpoints only). |
| `403` | `http_403` | Valid token but insufficient role. |
| `404` | `http_404` | Route not found. |
| `405` | `http_405` | Wrong HTTP method. |
| `422` | `validation_error` | Request body failed Pydantic validation. `details` is a list of field errors, each with `loc` (path), `msg`, and `type`. |
| `429` | `rate_limit_exceeded` | Too many requests. Retry after `Retry-After` seconds (default 60). |
| `500` | `internal_server_error` | Unhandled server error. Message is generic — never leaks internals. |
| `501` | `http_501` | Endpoint exists in the contract but is not yet implemented. |
| `502` | `http_502` | Upstream failure — LLM provider or ChromaDB unavailable. Retry with exponential backoff. |

### Handling 422 field errors

The `details` array follows Pydantic v2 format. Each item has:
- `loc`: path to the invalid field, e.g. `["body", "subject_area"]`
- `msg`: human-readable description
- `type`: machine-readable error type, e.g. `"missing"`, `"value_error"`

Example — rendering field errors in a form:
```typescript
if (response.status === 422) {
  const { details } = body.error;
  for (const err of details) {
    const fieldName = err.loc[err.loc.length - 1];  // last segment
    setFieldError(fieldName, err.msg);
  }
}
```

---

## 8. Enum reference

Enum values are **case-insensitive** — the API accepts `"BIOLOGY"`,
`"Biology"`, and `"biology"` identically. The canonical form in
responses is always lowercase.

### `SubjectArea`

```
mathematics  biology  chemistry  physics
english      history  geography  science
religious_education  computer_science
```

### `EducationLevel`

```
primary            lower_secondary
upper_secondary    tertiary
```

### `DifficultyLevel` (CBT only)

```
remember  understand  apply  analyse  evaluate  create
```

---

## 9. Rate limiting

The tutor endpoints (`/chat`, `/questions`, `/revision`) share the
`RATE_LIMIT_AI` tier.

| Tier | Default limit | Env var |
|---|---|---|
| AI (tutor, revision, questions) | `20/minute` | `RATE_LIMIT_AI` |
| Auth (login, register, refresh) | `5/minute` | `RATE_LIMIT_AUTH` |

When a limit is exceeded the response is:
```
HTTP 429 Too Many Requests
Retry-After: 60

{ "error": { "code": "rate_limit_exceeded", "message": "Too many requests. Please try again later.", "details": "..." } }
```

**Frontend strategy:** Honour the `Retry-After` header. Disable the
send button and show a countdown timer. Do not retry automatically on
429.

> **Note:** The limiter is per-process in-memory. Under multi-worker
> deploys (`WEB_CONCURRENCY=2`) the effective limit is approximately
> `N × configured_rate`. This is a known, documented limitation.

---

## 10. Not-yet-implemented endpoints

These routes exist in the API contract and return `501 Not Implemented`.
Do not surface them in the frontend until they are marked real.

| Endpoint | Status |
|---|---|
| `POST /api/v1/chat/stream` | 501 — streaming SSE, not yet built |
| `POST /api/v1/lesson` | 501 — lesson plan generation |
| `POST /api/v1/search` | 501 — keyword search |
| `GET /api/v1/knowledge` | 501 — CKO listing |
| `GET /api/v1/knowledge/{id}` | 501 — single CKO detail |
| `POST /api/v1/evaluation` | 501 — response evaluation |
| `GET /api/v1/admin/statistics` | 501 — service statistics |

**Real (usable today):**
`POST /chat`, `POST /questions`, `POST /revision`,
`POST /cbt/generate`, `POST /cbt/submit`,
`POST /search/semantic`,
`POST /knowledge/upload`, `POST /knowledge/process`,
`GET /knowledge/jobs`, `GET /knowledge/statistics`,
`GET /admin/health`,
all `/auth/*` routes.

---

## 11. Recommended frontend patterns

### TypeScript types

Generate from the live OpenAPI schema rather than maintaining manual
types. With the backend running locally:

```bash
npx openapi-typescript http://localhost:8000/openapi.json \
  --output apps/web/lib/api/types.ts
```

Or add it as a dev script in `apps/web/package.json`:
```json
"scripts": {
  "generate:api-types": "openapi-typescript http://localhost:8000/openapi.json -o lib/api/types.ts"
}
```

### API client pattern

```typescript
// apps/web/lib/api/tutor.ts

import type { paths } from "./types";

type ChatRequest =
  paths["/api/v1/chat"]["post"]["requestBody"]["content"]["application/json"];
type ChatResponse =
  paths["/api/v1/chat"]["post"]["responses"]["200"]["content"]["application/json"];

export async function askTutor(
  body: ChatRequest,
  token: string,
): Promise<ChatResponse["data"]> {
  const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/chat`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(body),
  });

  const json = await res.json();

  if (!res.ok) {
    // json.error is always present on non-2xx
    throw new ApiError(res.status, json.error.code, json.error.message);
  }

  return json.data;
}
```

### Conversation thread management

`conversation_id` is opaque to the backend — it is whatever string the
frontend assigns. A UUID generated client-side on "New conversation" is
sufficient:

```typescript
import { v4 as uuid } from "uuid";

// On "New conversation"
const conversationId = uuid();

// On every subsequent send in the same thread
const response = await askTutor({
  text: userMessage,
  conversation_id: conversationId,
  subject_area: selectedSubject,
});

// Echo is always present — assert it matches
console.assert(response.conversation_id === conversationId);
```

### Confidence indicator

```typescript
function confidenceLabel(c: number): "high" | "medium" | "low" {
  if (c >= 0.7) return "high";
  if (c >= 0.4) return "medium";
  return "low";
}

// In the UI:
// high   → no indicator shown (answer is well-grounded)
// medium → subtle "Based on limited curriculum sources"
// low    → visible "This answer may not be curriculum-aligned"
```

### Sources panel

`sources` is empty when no curriculum documents are indexed. Always
guard against an empty array:

```typescript
{sources.length > 0 && (
  <SourcesPanel sources={sources} />
)}
```

Each source has a `text_preview` — truncate at ~120 characters for
the collapsed view, expand on click.

### Error handling

```typescript
class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string,
    message: string,
  ) {
    super(message);
  }
}

try {
  const data = await askTutor(body, token);
  // happy path
} catch (err) {
  if (err instanceof ApiError) {
    switch (err.status) {
      case 400:
        // Show err.message to user (safe, no internals)
        toast.error(err.message);
        break;
      case 422:
        // Field-level validation — handled in form
        break;
      case 429:
        // Rate limit — disable input, show countdown
        setRateLimited(true);
        break;
      case 502:
        // Upstream error — retry with backoff
        await retryWithBackoff(() => askTutor(body, token));
        break;
      default:
        toast.error("Something went wrong. Please try again.");
    }
  }
}
```

### Retry with exponential backoff (502 only)

```typescript
async function retryWithBackoff<T>(
  fn: () => Promise<T>,
  maxAttempts = 3,
  baseDelayMs = 1000,
): Promise<T> {
  for (let attempt = 0; attempt < maxAttempts; attempt++) {
    try {
      return await fn();
    } catch (err) {
      if (err instanceof ApiError && err.status === 502 && attempt < maxAttempts - 1) {
        await new Promise((r) => setTimeout(r, baseDelayMs * 2 ** attempt));
        continue;
      }
      throw err;
    }
  }
  throw new Error("unreachable");
}
```

---

## Appendix — `request_id` field in bug reports

Every tutor response includes a `request_id` UUID. Log it client-side
with every request so support engineers can correlate with server
structlog entries (`grep request_id=<uuid>` in the server logs):

```typescript
console.debug("[UEIE tutor]", {
  request_id: data.request_id,
  conversation_id: data.conversation_id,
  confidence: data.confidence,
  retrieved_count: data.metadata.retrieved_count,
  llm_provider: data.metadata.llm_provider,
});
```

---

*Last updated: August 2026 — reflects API v1 with RAG pipeline and
typed response schemas. Check `CHANGELOG.md` for subsequent updates.*
