# Learning Session

Session lifecycle, conversation history, progress snapshots, and an
interface-only recommendation seam — the state a future Tutor/CBT/
Revision flow would read and write, without this milestone implementing
any of that flow itself.

## Models

| Model               | Purpose                                                                 |
|-----------------------|--------------------------------------------------------------------------|
| `LearningSession`    | Aggregate root: identity, `SessionStatus`, `SessionContext`, full `history` |
| `SessionContext`     | Current curriculum metadata (subject/level/grade/topic/curriculum version) + active `LearningObjective`s |
| `ConversationTurn`   | One turn of dialogue (`ConversationRole`: student/tutor/system) |
| `ProgressSnapshot`   | A point-in-time record of what's been covered — no computed mastery/score |

`LearningObjective` is re-exported from `app.domain.learning`, not
redefined — see `app/domain/README.md`.

`SessionContext.curriculum_filter` is a computed property returning a
`SearchFilter` (the same scoping shape Retrieval and the AI Orchestrator
already use) built from the context's own fields, or `None` if nothing is
set — so a session's curriculum scope can be handed straight to
`RetrievalService.retrieve()` or `KnowledgeRepository.search()` without
any translation step.

## Lifecycle

```
SessionService.create_session(student_id, context)
  │
  ▼
LearningSession (status=ACTIVE)
  │
  ├── update_context() / set_current_topic()   — curriculum metadata + topic tracking
  ├── append_turn() / get_history()             — conversation history
  ├── record_progress() / latest_progress()     — point-in-time ProgressSnapshots
  │
  ▼
end_session(status=COMPLETED | ABANDONED)
```

`SessionService` (`services/`) is the facade — every method above is a
thin, injected-repository call plus basic state-copy bookkeeping (Pydantic
`model_copy(update=...)`), never a pedagogical decision.

## Directory map

| Directory          | Contents                                                        |
|----------------------|--------------------------------------------------------------------|
| `models/`           | `LearningSession`, `SessionContext`, `ConversationTurn`, `ProgressSnapshot`, `SessionStatus`, `ConversationRole` |
| `sessions/`         | `BaseSessionRepository` (ABC) + `InMemorySessionRepository`, exceptions |
| `progress/`         | `BaseProgressRepository` (ABC) + `InMemoryProgressRepository`      |
| `history/`          | `ConversationHistoryService` — append/read a session's turns       |
| `recommendations/`  | `BaseRecommendationProvider` (ABC only — see below)                |
| `services/`         | `SessionService` — the facade above                                |

## Why `recommendations/` has no concrete implementation

Deciding *what a learner should work on next* is a pedagogical judgement
call — business logic this task explicitly rules out. `BaseRecommendationProvider`
exists so a future milestone has a defined seam to implement real
recommendation logic against, exactly like `app.ai.skills.base.BaseSkill`
(no concrete skill existed until the Tutor Skill milestone) and
`app.evaluation.scorer.base.BaseScorer` (still no concrete implementation
anywhere in this codebase).

## Why grading/mastery computation is out of scope

`ProgressSnapshot` records *what happened* (which objectives were
covered, how many turns occurred) — it never computes *how well* the
learner is doing. That would require a grading/mastery model, which is
squarely business logic. `app.domain.grading` defines the structural
shape a future scoring skill could use (`GradingScale`, `GradeBand`), but
nothing in `app.learning` invokes it.

## Relationship to other packages

- **`app.ai.models.models.ConversationContext`** (AI Orchestrator
  milestone): a much smaller, single-request-scoped shape (just
  `conversation_id`/`turn_index`/`history_summary`) used to plan *one*
  request. `LearningSession` is the actual persisted, multi-turn record a
  future orchestrator call would read `history` from to populate that
  smaller shape — the two are complementary, not duplicates, and neither
  package imports the other.
- **`app.knowledge.repository`**: `BaseSessionRepository`/
  `InMemorySessionRepository` deliberately mirror `KnowledgeRepository`/
  `InMemoryKnowledgeRepository`'s shape (create/get/update/delete-adjacent,
  list) — the same storage pattern applied to a different aggregate.

## What this milestone does not do

No tutoring, CBT, marking, or grading logic; no LLM calls; no
recommendation logic; no filesystem-backed session repository (the
Knowledge Repository milestone's in-memory + filesystem pair is not
mirrored here — only in-memory, since nothing in this task's "Support"
list requires durability across process restarts; a filesystem backend
could be added later behind the same `BaseSessionRepository` interface).

## Tests

Tests live under `apps/intelligence/tests/learning/`, matching every
other package in this codebase.
