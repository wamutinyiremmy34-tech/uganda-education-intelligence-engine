# CBT Skill

The second concrete `BaseSkill` implementation in the codebase (after the
Tutor Skill). Generates and marks Computer-Based Tests from curriculum
content already in the Knowledge Repository.

## Why this skill never calls an LLM

Every CKO already carries its own `assessment_items` — real,
curriculum-authored questions with a known `correct_answer`,
`explanation`, and `marks` (see `app.knowledge.schemas.content.
AssessmentItem`), extracted during ingestion by `app.knowledge.generator`.
Generating exam content via an LLM would mean:

- **Hallucination risk in a high-stakes context.** A tutor's explanation
  being slightly off is recoverable; an exam question with a wrong
  "correct answer" silently mis-marks every student who answers it
  correctly.
- **Duplicating work that ingestion already did.** The whole point of
  `AssessmentItem` existing on every CKO is that this question-authoring
  step already happened, once, under quality review (see
  `app/quality/README.md`).

So `CBTService.generate()` **selects and samples** from real
`AssessmentItem`s already in the repository rather than generating new
ones, and `CBTService.submit()` marks by deterministic string comparison
against the known `correct_answer` — no LLM call, no ambiguity, fully
testable without mocking anything non-deterministic.

## Flow

```
CBTRequest
  │
  ▼
AIOrchestrator.plan(ai_request)         — "determine curriculum metadata"
  │                                        (never bypassed — same pattern as TutorService)
  ▼
RetrievalProvider.retrieve(query)       — curriculum content matching the
  │                                        request's scope (never bypassed)
  ▼
Pool retrieved CKOs' assessment_items,  — filtered by difficulty / question
filtered + de-duplicated                  type, deduplicated by (cko_id, item code)
  │
  ▼
Random sample of num_questions          — via an injectable random.Random,
  │                                        so tests are deterministic
  ▼
GeneratedCBT saved server-side          — full AssessmentItems, incl. answers
  │                                        (app.ai.skills.cbt.services.repository)
  ▼
CBTResponse                             — student-facing: question, options,
                                           type, difficulty, marks — NEVER the
                                           correct_answer or explanation
```

```
CBTSubmission (cbt_id + answers)
  │
  ▼
Look up the GeneratedCBT by cbt_id      — raises CBTNotFoundError if unknown/expired
  │
  ▼
Per-question deterministic grading      — case/whitespace-insensitive string
  │                                        comparison against correct_answer
  ▼
CBTResult                                — per-question correctness, marks
                                            awarded, and the real explanation
```

## Never bypassed

Same discipline as `TutorService`: `AIOrchestrator.plan()` always runs
(determines `curriculum_filter`/`skill_name`); retrieval always runs
through the injected `RetrievalProvider` when the plan requires it
(reusing the exact same Protocol `app.ai.skills.tutor.services.protocols.
RetrievalProvider` already defines — not a second, parallel interface).

## Security: answers never leave the server before marking

`CBTQuestion` (in `CBTResponse`) has no `correct_answer`/`explanation`
fields at all — it is a structurally different model from the internal
`GeneratedQuestion` (in `services/repository.py`), which the client never
sees. Marking always re-derives correctness server-side from the stored
`GeneratedCBT`, never from anything the client sends back except the
submitted answer text.

## Dependency injection

`CBTService.__init__` takes `orchestrator: AIOrchestrator`,
`retrieval_service: RetrievalProvider`, and optionally
`cbt_repository: BaseCBTRepository` (defaults to `InMemoryCBTRepository`)
and `rng: random.Random` (for deterministic tests) — the same
constructor-injection style as `TutorService`.

## `CBTSkill` — the `BaseSkill` adapter

Mirrors `app.ai.skills.tutor.services.tutor_skill.TutorSkill`. Since
`AIRequest`/`OrchestrationContext` carry no fields for
`num_questions`/`difficulty`/`question_types` (they were designed for
conversational skills), the adapter defaults them (10 questions, any
difficulty/type). `CBTService.generate(CBTRequest)` remains the primary
entry point for callers needing full control over those options.

## What this milestone does not do

Does not generate new question content via an LLM (see above — a
deliberate, disclosed choice, not a gap). Does not persist `GeneratedCBT`
records beyond the process's in-memory lifetime by default (a future
milestone could inject a persistent `BaseCBTRepository` implementation
behind the same interface, mirroring `KnowledgeRepository`'s
in-memory/filesystem pair). Does not implement partial-credit marking for
long-answer/calculation items — every item type is marked all-or-nothing
via exact string match.

## Tests

Tests live under `apps/intelligence/tests/ai/skills/cbt/`, matching every
other package in this codebase.
