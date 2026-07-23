# Tutor Skill

The first concrete `BaseSkill` implementation in the codebase (see
`app/ai/skills/base.py` — until this milestone, no subclass existed).
This is also the **first package in this codebase allowed to call an LLM
for a real response** — every prior milestone (Knowledge Repository,
Retrieval Layer, AI Orchestrator, API v1 Contract) was deliberately
architecture-only.

## Request lifecycle

```
TutorRequest
  │
  ▼
TutorService._validate()                 — cross-field business rules
  │
  ▼
AIOrchestrator.plan(ai_request)           — "determine curriculum metadata"
  │                                         (never bypassed — see below)
  ▼
RetrievalService.retrieve(query)          — only when plan.requires_retrieval
  │                                         (never bypassed — see below)
  ▼
TutorContext                              — request + curriculum_filter +
  │                                         retrieved_ckos + prompt_template_id
  │                                         + conversation_history (if a
  │                                         LearningSession was passed in)
  ▼
TutorPromptBuilder.build(context)         — System Prompt + Curriculum
  │                                         Context + Retrieved Knowledge +
  │                                         Conversation History + Student
  │                                         Question
  ▼
_validate_prompt() + count_tokens()        — non-empty, contains the
  │                                         question; approximate token
  │                                         count recorded in metadata
  ▼
BaseLLM.generate(GenerateRequest)         — the configured LLM provider
  │                                         (never hardcoded — see below)
  ▼
TutorResponseParser.parse(llm_response)   — structured fields, or a
  │                                         graceful fallback
  ▼
TutorResponseEvaluator.evaluate(...)      — "evaluate response" ->
  │                                         RubricScore -> confidence
  ▼
TutorResponse
```

## Never bypassed

- **AI Orchestrator**: `TutorService.tutor()` builds an `AIRequest` from the
  `TutorRequest` and calls `AIOrchestrator.plan()` unconditionally — that
  call *is* "determine curriculum metadata" (it produces
  `curriculum_filter` and `prompt_template_id`), plus `requires_retrieval`
  and `skill_name`, which `TutorService` also uses and surfaces in
  `TutorResponse.metadata`.
- **Retrieval**: when `plan.requires_retrieval` is `True` (the default for
  `Intent.TUTOR`, see `app/ai/orchestrator/orchestrator.py`'s
  `DEFAULT_RETRIEVAL_INTENTS`), `TutorService` calls a `RetrievalProvider`
  (see "Dependency injection" below) with a `RetrievalQuery` built from the
  plan's own `curriculum_filter` — never invents CKOs, never skips the
  call, never queries the Knowledge Repository directly.
- **LLM provider**: `TutorService` depends on `BaseLLM` (constructor DI),
  never on a specific provider class. Composition roots can inject
  `GemmaProvider` or any future `BaseLLM` implementation without touching
  this package.

## Dependency injection

`TutorService.__init__` takes:

| Parameter          | Type                                          | Default                  |
|---------------------|-----------------------------------------------|---------------------------|
| `orchestrator`      | `AIOrchestrator`                              | *(required)*              |
| `retrieval_service` | `RetrievalProvider` (`services/protocols.py`) | *(required)*              |
| `llm_provider`      | `BaseLLM`                                     | *(required)*              |
| `prompt_builder`    | `BaseTutorPromptBuilder`                      | `TutorPromptBuilder()`    |
| `response_parser`   | `TutorResponseParser`                         | `TutorResponseParser()`   |
| `evaluator`         | `TutorResponseEvaluator`                      | `TutorResponseEvaluator()`|

`RetrievalProvider` is a structural `Protocol` (`retrieve(query) ->
RetrievalResult`) rather than the concrete `RetrievalService` class —
Interface Segregation: the tutor flow only ever retrieves, never indexes,
so it shouldn't depend on `RetrievalService`'s indexing surface
(`index_cko`/`reindex_cko`/`remove_cko`/`count`). A real `RetrievalService`
satisfies this shape automatically; so does a lightweight test double.

`AIOrchestrator` is depended on directly (not behind a narrower interface)
so "do not bypass the AI Orchestrator" is enforced at the type level, not
just by convention. It is cheap, deterministic, and side-effect-free, so
tests use a real instance rather than mocking it — only the LLM provider
and the retrieval provider (the two collaborators with real I/O / heavy
external state) are test doubles, per the task's own instruction.

## Prompt architecture — "do not hardcode prompts"

`prompts/templates.py` is the **one** place actual prompt wording lives —
the system prompt, section headers, and the "no knowledge retrieved" note.
`prompts/builder.py`'s `TutorPromptBuilder` composes those fixed templates
with per-request data (curriculum filter, retrieved CKOs via
`CanonicalKnowledgeObject.to_retrieval_text()`, the student's question) —
it contains no prompt wording of its own. `TutorService` depends on the
abstract `BaseTutorPromptBuilder`, so an entirely different prompting
strategy can be swapped in via DI without touching `TutorService` or the
templates module.

The system prompt asks the LLM to reply with a single JSON object
(`answer`/`key_points`/`examples`/`practice_questions`/`learning_outcomes`)
so parsing is deterministic — see `TutorResponseParser`.

## Response parsing and evaluation

`TutorResponseParser` tries to parse the LLM's raw text as that JSON
shape. If the provider — including the current `GemmaProvider`, which is
still a documented placeholder returning fixed non-JSON text — returns
anything else, the whole raw response becomes `answer` with empty
structured fields (`is_structured=False` in the response metadata) rather
than raising. A malformed LLM response degrades gracefully.

`TutorResponseEvaluator` is the skill's "evaluate response" step. It is
**not** an LLM call, and it is **not** a full `app.evaluation`
`BaseScorer`/`Rubric` wiring — no concrete `BaseMetric` or `BaseScorer`
exists anywhere in the codebase (see `app/evaluation`'s own README:
architecture only). Building the framework's first real scorer is out of
scope for this skill. Instead, the evaluator reuses `app.evaluation`'s own
`MetricType`/`CriterionScore`/`RubricScore` *shapes* directly — so this
skill's evaluation output is structurally consistent with the wider
Evaluation Framework — while the scoring itself is simple, deterministic,
and scoped entirely to this skill:

- **Groundedness** (60% weight): fraction of retrieved CKOs whose
  `KnowledgeContent.key_terms` are mentioned anywhere in the answer.
- **Completeness** (40% weight): a length heuristic (word count vs. a
  40-word target).

`RubricScore.overall_score` (0–100) becomes `TutorResponse.confidence`
(0.0–1.0).

## Learning Session integration, prompt validation, and token counting

`TutorService.tutor(request, *, session=None)` accepts an optional
`app.learning.models.models.LearningSession`. When one is given, its
recent turns are pulled via the existing `ConversationHistoryService`
(`app.learning.history`) and rendered into a "Conversation History"
prompt section (`prompts/templates.py`'s `CONVERSATION_HISTORY_HEADER`) —
no new session-storage or history logic was added; this only *consumes*
what `app.learning` already provides. `TutorResponse.metadata["session_id"]`
records which session (if any) was used.

Before calling the LLM, the built prompt is validated
(`_validate_prompt`): non-empty, and contains the student's question —
raising `TutorPromptValidationError` otherwise. Its approximate length is
also recorded via `app.ai.prompt_engine.validators.token_counter.
count_tokens()` (a ~4-chars-per-token estimate, no new tokenizer
dependency) as `TutorResponse.metadata["prompt_tokens_estimated"]`.

## `TutorSkill` — the `BaseSkill` adapter

`services/tutor_skill.py`'s `TutorSkill` is a thin adapter satisfying
`BaseSkill` (`name` -> `"tutor_skill"`, matching
`SkillRegistry.skill_name_for(Intent.TUTOR)`; `intent` -> `Intent.TUTOR`;
`execute(context: OrchestrationContext)`), for a future generic
skill-dispatch mechanism that already holds an `OrchestrationContext` and
looks skills up by registered name. It reconstructs a `TutorRequest` from
the context and delegates to `TutorService.tutor()` — meaning
`AIOrchestrator.plan()` runs a second time inside `TutorService` in that
path. This is an accepted, disclosed simplification: `plan()` is pure and
side-effect-free, so the minor redundancy has no correctness cost.
`TutorService.tutor(TutorRequest)` remains the primary entry point for
direct callers.

## What this package does not do

- Does not build a general-purpose `app.evaluation` scorer — see
  "Response parsing and evaluation" above.
- Does not implement CBT generation, marking, revision, or lesson
  planning — only `Intent.TUTOR` has a concrete skill.

**No longer true, as of the first end-to-end pipeline milestone:**
`POST /api/v1/chat` now constructs a real `TutorService` (see
`app/api/dependencies/tutor.py`) — real `RetrievalService`
(SentenceTransformer + ChromaDB + `FilesystemKnowledgeRepository`) and
`GemmaProvider`, wired through FastAPI `Depends` — and exposes it through
a route; `GemmaProvider.generate()` now makes real HTTP calls (with
retries/timeout) whenever `GEMMA_API_KEY` is configured, falling back to
its original placeholder behaviour otherwise (see
`app/engine/llm/gemma.py`).

## Tests

Tests live under `apps/intelligence/tests/ai/skills/tutor/`, not nested
under this package's own `tests/` (there is no `tests/` subpackage here on
disk), matching every other package in this codebase — `pyproject.toml`'s
`testpaths = ["tests"]` and pytest's auto-discovery expect tests outside
`app/`.
