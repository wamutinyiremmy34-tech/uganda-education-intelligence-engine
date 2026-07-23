# Prompt Engine

A skill-agnostic prompt architecture: templates, a registry, a
skill-agnostic context, and the build → validate → render pipeline every
future skill's prompt-building will compose. **No prompt content is
authored anywhere in this package** — every default template's
description says so explicitly, matching the convention `app.ai.prompts`
established.

## Pipeline

```
Intent
  │
  ▼
PromptRegistry.get(intent)              — resolve the registered PromptTemplate
  │                                        (identity + required_sections; no content)
  ▼
ContextBuilder.build(...)               — assemble a skill-agnostic PromptContext
  │                                        (learner/conversation state, curriculum
  │                                        scoping, retrieved knowledge, an `extra`
  │                                        bag for skill-specific data)
  ▼
BasePromptBuilder.build(template, ctx)  — decide each required section's TEXT
  │                                        (no concrete implementation ships here —
  │                                        this is content authorship, deferred)
  ▼
BasePromptValidator.validate(...)        — check every required section is present
  │                                        and non-blank (structural, not quality)
  ▼
BasePromptRenderer.render(sections)      — join sections into one final string
```

`PromptEngineService` (`services/`) wraps the first two steps as
`prepare()` (always available — no content needed) and the last three as
`render()` (needs a caller-supplied `BasePromptBuilder`; composes it with
this service's own validator and renderer).

## Directory map

| Directory     | Contents                                                              |
|----------------|------------------------------------------------------------------------|
| `models/`      | `PromptSection`, `PromptTemplate`, `PromptContext`, `PromptPreparation` |
| `templates/`   | `DEFAULT_TEMPLATES` — one placeholder per supported skill               |
| `registry/`    | `PromptRegistry` — mutable Intent -> PromptTemplate lookup              |
| `builders/`    | `BasePromptBuilder` (abstract only), `BaseContextBuilder`/`ContextBuilder` (concrete) |
| `renderers/`   | `BasePromptRenderer` (abstract), `SectionPromptRenderer` (concrete)     |
| `validators/`  | `BasePromptValidator` (abstract), `RequiredSectionsValidator` (concrete)|
| `services/`    | `PromptEngineService` — the facade above                                |

## Supported skills

`Intent.TUTOR`, `CBT`, `REVISION`, `LESSON_PLANNING`, `MARKING`,
`CONTENT_SUMMARIZATION` ("Summarization" in the task) — six of
`app.ai.routing.enums.Intent`'s eight members, matching this task's
explicit list. `Intent` (already the platform's single vocabulary for
"which capability") is reused rather than inventing a second, parallel
skill enum. `QUESTION_ANSWERING` and `CURRICULUM_SEARCH` simply have no
default template registered yet; `PromptRegistry.register()` can add one
at any time.

## Why some interfaces have a concrete implementation and one doesn't

Every earlier milestone in this codebase drew the same line: give a
concrete implementation to anything that's genuinely content-free
(routing, selection, structural assembly), and leave anything that
requires authored wording abstract-only. Applied here:

- **`PromptRegistry`** — concrete. A lookup, exactly like
  `SkillRegistry`/`DeterministicPromptSelector`.
- **`ContextBuilder`** — concrete. Pure data assembly from already-known
  inputs, exactly like `app.ai.context.builder.ContextBuilder`.
- **`SectionPromptRenderer`** — concrete. Joining already-decided section
  text under plain markdown headings is structural, not wording
  authorship — the same kind of boilerplate
  `app.ai.skills.tutor.prompts.builder.TutorPromptBuilder` already uses
  for its own section headers.
- **`RequiredSectionsValidator`** — concrete. Checking presence/non-
  blankness of required sections is structural, not a quality judgement.
- **`BasePromptBuilder`** — **abstract only.** Deciding what a section's
  text actually *says* is content authorship — the one thing this task
  says not to do yet.

## Relationship to existing prompt-related code

- **`app.ai.prompts.template.PromptTemplate` / `BasePromptSelector` /
  `DeterministicPromptSelector`** (AI Orchestrator milestone, untouched):
  a narrower concern — `AIOrchestrator.plan()` uses it only to name
  *which* `template_id` applies to an intent, as one field on its
  `OrchestrationPlan`. This package is the broader engine a future
  milestone would use to actually build and render that template's
  prompt. The two `PromptTemplate` models are intentionally similar in
  shape (identity + version + description, no content) — this package's
  version adds `required_sections`, the one thing this engine needs that
  the orchestrator's selector didn't.
- **`app.ai.skills.tutor.prompts.templates` / `builder.TutorPromptBuilder`**
  (Tutor Skill milestone, untouched): the *only* place real prompt
  wording exists in the codebase so far, and it is skill-specific and
  concrete. It predates `BasePromptBuilder` and is not refactored onto it
  here — that would mean modifying an already-shipped, tested, unrelated
  module. A future migration could reimplement it as a
  `BasePromptBuilder` subclass registered in a `PromptRegistry`; that is
  out of scope for this milestone.
- **Two classes literally named `ContextBuilder` now exist** in this
  codebase (`app.ai.context.builder.ContextBuilder` and
  `app.ai.prompt_engine.builders.context_builder.ContextBuilder`) — this
  mirrors the existing, disclosed precedent of two classes named
  `AIOrchestrator` (`app.engine.orchestrator` vs. `app.ai.orchestrator`).
  Each is scoped to its own package and never imported across the
  boundary.

## What this milestone does not do

No prompt content, no LLM calls, no tutoring/CBT/marking logic. `render()`
does nothing useful until a future milestone supplies a real
`BasePromptBuilder` — this milestone only proves the build → validate →
render composition works, using test doubles (see the test suite).

## Tests

Tests live under `apps/intelligence/tests/ai/prompt_engine/`, matching
every other package in this codebase.
