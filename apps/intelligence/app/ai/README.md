# AI Orchestration Layer

> Receive a request, deterministically decide what should happen next.
> No LLM is called anywhere in this package. No tutoring, CBT, or marking
> logic exists here. No prompt content is written here.

---

## Table of Contents

1. [Orchestrator architecture](#1-orchestrator-architecture)
2. [Request lifecycle](#2-request-lifecycle)
3. [Relationship to the existing `app.engine` orchestrator](#3-relationship-to-the-existing-appengine-orchestrator)
4. [Skill architecture](#4-skill-architecture)
5. [Prompt architecture](#5-prompt-architecture)
6. [Package layout](#6-package-layout)
7. [Quick-start example](#7-quick-start-example)
8. [Future LLM integration](#8-future-llm-integration)
9. [Running the tests](#9-running-the-tests)

---

## 1. Orchestrator architecture

```
AIRequest                                             models/
   │  text, requested_intent, subject_area, topic_code,
   │  curriculum_version_id, student, conversation
   ▼
BaseIntentRouter.route(request)                       routing/
   │  DeterministicIntentRouter — requested_intent if
   │  set, else a configured default. No free-text
   │  classification anywhere.
   ▼
Intent                                                 routing/enums.py
   │  TUTOR · CBT · REVISION · LESSON_PLANNING ·
   │  QUESTION_ANSWERING · CONTENT_SUMMARIZATION ·
   │  MARKING · CURRICULUM_SEARCH
   │
   ├──▶ SkillRegistry.skill_name_for(intent)            skills/registry.py
   ├──▶ intent in retrieval_intents?                     orchestrator/orchestrator.py
   ├──▶ BasePromptSelector.select(intent)                 prompts/
   └──▶ request.curriculum_version_id (passthrough)
   │
   ▼
BaseContextBuilder.build(request)                       context/
   │  ContextBuilder — assembles student/curriculum/
   │  conversation metadata already on the request;
   │  no retrieval call happens here.
   ▼
OrchestrationPlan                                       models/
   intent, skill_name, requires_retrieval,
   prompt_template_id, curriculum_version_id, context

AIOrchestrator                                          orchestrator/
   ties router + context builder + prompt selector +
   skill registry together into plan(request) -> OrchestrationPlan

OrchestrationService                                    services/
   convenience facade: plan_for_text(...) builds an
   AIRequest from plain keyword args and calls
   AIOrchestrator.plan() for you
```

Every arrow above is a deterministic function call — nothing here infers
anything from `request.text` with a model, nothing retrieves anything,
nothing calls an LLM, and nothing generates a response.

---

## 2. Request lifecycle

1. A caller builds an `AIRequest` (or uses `OrchestrationService.plan_for_text()`
   to build one from plain arguments).
2. `AIOrchestrator.plan()`:
   - Routes to an `Intent` via the injected `BaseIntentRouter`.
   - Looks up the required skill's *name* via `SkillRegistry` (no skill is
     instantiated or run).
   - Decides whether retrieval is needed for this intent (a configurable,
     disclosed default set — see `orchestrator.py`'s `DEFAULT_RETRIEVAL_INTENTS`).
   - Looks up which prompt template *should later be used*, by identity
     only — no template body exists anywhere in this package.
   - Passes `request.curriculum_version_id` straight through as "which
     curriculum version applies" — this milestone does not attempt to
     *resolve* an unset version from a `CurriculumVersionRegistry`; it only
     reports what the request already specified (see §8).
   - Builds an `OrchestrationContext` via the injected `BaseContextBuilder`.
3. The result is an `OrchestrationPlan` — a complete, inert description of
   what should happen next. Nothing in this package executes it.

---

## 3. Relationship to the existing `app.engine` orchestrator

`app.engine.orchestrator.orchestrator.AIOrchestrator` already existed
before this milestone — an early, simple class that takes a capability,
applies a placeholder prompt-template string, and calls a `BaseLLM`
provider directly (`await self._llm.generate(...)`).

**This package's `app.ai.orchestrator.orchestrator.AIOrchestrator` is a
different class with the same name, at a different module path**, built
for this milestone specifically. The distinction:

| | `app.engine.orchestrator` (existing) | `app.ai.orchestrator` (this package) |
|---|---|---|
| Calls an LLM | Yes (`BaseLLM.generate()`) | **Never** |
| Capability vocabulary | `Capability` (4 values: tutor/assessment/curriculum/general) | `Intent` (8 values, per this task) |
| Prompt handling | Builds an actual prompt string (`f"[TUTOR] {prompt}"`) | Only *names* a template id — no content |
| Context assembly | None | `OrchestrationContext` (student/curriculum/conversation/retrieved-CKO shape) |
| Retrieval awareness | None | Decides `requires_retrieval` per intent |
| Output | `OrchestratorResponse` (LLM's generated text) | `OrchestrationPlan` (a decision, nothing generated) |

Neither class was modified to build the other — `app.engine` is untouched.
A future milestone's likely shape: something calls
`AIOrchestrator.plan()` (this package) first to decide *what* should
happen, then a real skill implementation (§4) uses that plan to actually
call an LLM — quite possibly via the existing `app.engine.llm.BaseLLM`
abstraction, not by duplicating it.

---

## 4. Skill architecture

`BaseSkill` (`skills/base.py`) is the abstract contract every AI capability
will eventually implement: `name`, `intent`, and an async `execute(context)`.
**No concrete `BaseSkill` exists anywhere in this package** — no tutoring
logic, no CBT generation, no marking logic, nothing that calls an LLM.

`SkillRegistry` (`skills/registry.py`) maps each `Intent` to the *name* a
future skill must register itself under:

```python
Intent.TUTOR                   -> "tutor_skill"
Intent.CBT                     -> "cbt_skill"
Intent.REVISION                -> "revision_skill"
Intent.LESSON_PLANNING          -> "lesson_planning_skill"
Intent.QUESTION_ANSWERING        -> "question_answering_skill"
Intent.CONTENT_SUMMARIZATION      -> "content_summarization_skill"
Intent.MARKING                     -> "marking_skill"
Intent.CURRICULUM_SEARCH             -> "curriculum_search_skill"
```

This is enough for `AIOrchestrator` to answer "which skill is required"
today, without any skill existing to actually run.

---

## 5. Prompt architecture

`PromptTemplate` (`prompts/template.py`) carries **identity and metadata
only** — `template_id`, `intent`, `version`, `description`. There is
deliberately no `content` / `system_prompt` / `body` field anywhere on this
model; every default template's own `description` says so explicitly
("content not yet authored"). `DeterministicPromptSelector` resolves a
`PromptTemplate` by `Intent` lookup against a fixed, injectable registry —
one placeholder template per `Intent` by default.

---

## 6. Package layout

```
app/ai/
├── models/models.py            AIRequest, StudentContext, ConversationContext,
│                                  OrchestrationContext, OrchestrationPlan
├── routing/
│   ├── enums.py                  Intent (8 values)
│   └── router.py                  BaseIntentRouter (ABC), DeterministicIntentRouter
├── context/builder.py            BaseContextBuilder (ABC), ContextBuilder
├── prompts/template.py            PromptTemplate, BasePromptSelector (ABC), DeterministicPromptSelector
├── skills/
│   ├── base.py                     BaseSkill (ABC) — no implementation
│   └── registry.py                  SkillRegistry
├── orchestrator/orchestrator.py    AIOrchestrator, DEFAULT_RETRIEVAL_INTENTS
└── services/orchestration_service.py  OrchestrationService
```

Tests live at `apps/intelligence/tests/ai/`, matching every other
subsystem built in this project (`tests/knowledge/`, `tests/retrieval/`,
`tests/evaluation/`, ...) and `pyproject.toml`'s `testpaths = ["tests"]`,
rather than nested under `app/ai/tests/` — the same deliberate,
disclosed choice made in the Retrieval Layer's README.

---

## 7. Quick-start example

```python
from app.ai.services import OrchestrationService
from app.ai.routing import Intent
from app.knowledge.schemas.enums import SubjectArea

service = OrchestrationService()

plan = service.plan_for_text(
    "How do I add two fractions with the same denominator?",
    intent=Intent.TUTOR,
    subject_area=SubjectArea.MATHEMATICS,
    topic_code="T-003",
)

plan.intent                  # Intent.TUTOR
plan.skill_name               # "tutor_skill"          (not executed)
plan.requires_retrieval        # True
plan.prompt_template_id         # "tutor.v1"            (no content exists)
plan.context.curriculum_filter   # SearchFilter(subject_area=MATHEMATICS, topic_code="T-003", ...)
plan.context.retrieved_ckos       # []  — always empty today
```

---

## 8. Future LLM integration

Nothing in this package needs to change shape for the following future
steps — each is an additive integration, not a rewrite:

1. **Retrieval wiring**: something calls `RetrievalService.retrieve()`
   (from the Retrieval Layer milestone) using `plan.context.curriculum_filter`
   when `plan.requires_retrieval` is `True`, then re-builds the context (or
   calls `ContextBuilder.build(request, retrieved_ckos=...)` again) with
   real results.
2. **Curriculum version resolution**: today, `curriculum_version_id` is a
   straight passthrough of whatever the request specified. A future
   `AIOrchestrator` could optionally accept a `CurriculumVersionRegistry`
   and resolve an unset version via `resolve_effective()` — deliberately
   not implemented now, since that requires mapping a request's subject
   area to a `Curriculum.code`, which does not exist as a rule anywhere
   yet and would otherwise have to be invented.
3. **Skill execution**: a concrete `BaseSkill` subclass per `Intent`,
   registered under the exact name `SkillRegistry` already reserves,
   receives the `OrchestrationContext` and calls a real `BaseLLM` provider
   (see `app.engine.llm.base.BaseLLM`) — this is where an actual LLM call
   would first happen, strictly outside this package.
4. **Prompt content**: `PromptTemplate.template_id` becomes a real lookup
   key into wherever prompt bodies eventually live — this model's shape
   does not need to change, only a `content` field would need to be added
   for a persistence/authoring layer to use it.

---

## 9. Running the tests

```sh
cd apps/intelligence

pytest tests/ai/ -v
pytest tests/ai/ --cov=app/ai --cov-report=term-missing
```
