# Educational Intelligence Layer (EIL)

Five engines, composed by one facade (`IntelligenceService`), all
deterministic — **no LLM calls anywhere in this package**, and no
tutoring logic (this layer produces structured data — mappings,
sequences, recommendations, profiles, metrics — for a future skill to
consume, it never talks to a learner directly).

## The five engines

| Engine                  | Directory          | What it does                                                               |
|--------------------------|-----------------------|-----------------------------------------------------------------------------|
| Competency Engine        | `competencies/`      | Maps competencies to the topics/CKOs that develop them; checks curriculum alignment |
| Learning Path Engine     | `learning_paths/`    | Prerequisite dependency graph, topological sequencing, next-topic suggestion |
| Recommendation Engine    | `recommendations/`   | Prioritised study recommendations from progress, weak topics, history, and curriculum progression |
| Student Model            | `student_model/`     | `StudentProfile` and everything it aggregates, plus deterministic mastery updates |
| Knowledge Analytics      | `analytics/`         | Metrics for the Knowledge Repository, curriculum coverage, quality scores, and student progress |

`models/` holds value objects shared by two or more engines
(`TopicReference`, `MasteryBand`/`classify_mastery`) — everything
engine-specific lives in that engine's own `models.py`.

## Reused, not rebuilt

Every engine reads from data structures that already exist rather than
inventing parallel ones:

- **Competency definitions** are `app.domain.competency.Competency`
  (itself a re-export of `app.knowledge.schemas.curriculum.Competency`) —
  not redefined. `CompetencyMapper` builds its topic/CKO index by reading
  an injected `KnowledgeRepository` directly: every CKO already carries
  its own `competencies` list, so no new storage exists here.
- **Prerequisite relationships** are
  `app.knowledge.schemas.curriculum.Topic.prerequisite_topic_codes` — an
  existing field. `TopicDependencyGraph` is a read-side graph view over
  it, not a new prerequisite model.
- **Quality scores** are `app.quality.scoring.QualityScore` (from the
  Knowledge Acquisition Platform milestone) — `QualityAnalytics` is a
  thin wrapper over `app.quality.reports.QualityReportBuilder`, adding no
  new scoring logic of its own.

## Competency Engine

- **Definitions**: reused, not redefined (see above).
- **Mapping**: `CompetencyMapper` — `competencies_for_topic()`,
  `topics_for_competency()`, `ckos_for_competency()`, all computed on
  demand from the Knowledge Repository.
- **Lookup**: `CompetencyLookupService` — a read-optimised facade over
  the mapper for "just give me this one thing" queries.
- **Curriculum alignment**: `CurriculumAlignmentChecker.check_subject()`
  reports which topics in a subject have zero competencies attached
  (`AlignmentGap`s) and an overall `coverage_ratio`.

## Learning Path Engine

- **Prerequisite relationships**: `TopicDependencyGraph`, built from a
  list of `Topic`s (typically one subject's).
- **Dependency graph interfaces**: `BaseDependencyGraph` (ABC) —
  `prerequisites_of`, `dependents_of`, `is_satisfied`,
  `topological_order`.
- **Learning sequences**: `TopicDependencyGraph.topological_order()`
  (Kahn's algorithm, alphabetical tie-breaking for reproducibility) via
  `LearningSequencer.build_sequence()`. Raises `CycleDetectedError` if
  the prerequisite data contains a cycle — plain graph theory, no ML.
- **Suggested next topics**: `LearningSequencer.suggest_next_topics()` —
  every not-yet-completed topic whose prerequisites are already
  satisfied.

## Recommendation Engine

`RecommendationEngine.recommend()` takes already-computed inputs (kept
decoupled from `KnowledgeRepository`/`StudentProfileService` so it stays
a pure, easily-tested function — the facade does the composing) and
produces prioritised `StudyRecommendation`s from all four required
signals:

1. **Student progress** — `SubjectProgress`'s per-topic mastery.
2. **Weak topics** — `SubjectProgress.weak_topics`, scored highest
   (`priority = 100 - mastery_level`).
3. **Curriculum progression** — `NextTopicSuggestion`s from the Learning
   Path Engine (fixed priority 60).
4. **Learning history** — curriculum topics never yet studied (fixed
   priority 40, `RecommendationReason.UNPRACTICED`).

Recommendations are deduplicated by topic (a topic already flagged
`WEAK_TOPIC` isn't also listed as `UNPRACTICED`) and sorted by priority.

### `StudentRecommendationProviderAdapter` — fulfilling a disclosed seam

`app.learning.recommendations.BaseRecommendationProvider` was left
abstract-only in the Learning Session milestone, explicitly disclosed as
"no concrete implementation exists... a future milestone (real
recommendation logic) fills in." **`StudentRecommendationProviderAdapter`
is that implementation** — it wraps `RecommendationEngine` to satisfy
that interface. Because `BaseRecommendationProvider.recommend()` takes
only a `SessionContext` (no `student_id` — that lives one level up, on
`LearningSession`), the adapter is constructed per student rather than
looking up the student from the context.

## Student Model

`StudentProfile` aggregates `SubjectProgress` (per subject: `TopicMastery`
+ `CompetencyProgress`), a `LearningHistory` (append-only
`LearningHistoryEntry` log), and `current_recommendations`
(`StudyRecommendation`s, refreshed by `IntelligenceService.
get_recommendations()`).

**Mastery updates are a fixed-formula exponential moving average**:
`new_level = old_level + (target - old_level) * alpha` (target 100 for a
correct attempt, 0 for incorrect; `alpha = 0.3` by default, configurable)
— deterministic arithmetic, the same style as
`app.quality.scoring.QualityScorer` and
`app.ai.skills.tutor.services.evaluator.TutorResponseEvaluator`. A topic
is "weak" when its mastery falls in `MasteryBand.WEAK` (below 40/100 —
see `app.intelligence.models.mastery`).

`StudentProfileService` (constructor-injected `BaseStudentProfileRepository`,
defaulting to `InMemoryStudentProfileRepository`) is the only way profiles
are created or updated: `record_topic_attempt()`, `record_review()`,
`get_weak_topics()`, `save_recommendations()`.

## Knowledge Analytics

- **Knowledge repository**: `KnowledgeRepositoryAnalytics.
  repository_metrics()` — CKO counts by subject, status, education level.
- **Curriculum coverage**: `CurriculumCoverageAnalyzer.analyze()` — see
  "Reused, not rebuilt" above; this is deliberately the same computation
  as the Competency Engine's alignment check, reframed as a metric. This
  codebase has no independent "master list of topics that should exist"
  separate from what's been authored, so "coverage" here means "how
  completely already-authored content is aligned to competencies," not
  "authored vs. planned." A future milestone with a canonical curriculum
  topic registry could compute the stricter version.
- **Quality scores**: `QualityAnalytics.summarize()` — delegates entirely
  to `app.quality.reports.QualityReportBuilder`.
- **Student progress**: `StudentProgressAnalyzer.analyze()` — mastery-band
  distribution and weak-topic counts across every `StudentProfile`.

## `IntelligenceService` — the facade

The only class that composes all five engines together (`get_recommendations()`
is the fullest example: Student Model progress → Learning Path Engine
next-topic suggestions, scoped to topics the Knowledge Repository
actually has content for → Recommendation Engine scoring → persisted back
onto the profile). Every other method is a thin passthrough to one
engine, kept on the facade purely for a single, convenient entry point —
each engine's own classes remain fully usable (and independently tested)
without it.

## What this milestone does not do

No LLM calls anywhere. No tutoring/CBT/marking logic — this layer
produces recommendations and profiles, never a learner-facing answer. The
Retrieval Layer is untouched and never called from this package (the
Learning Path Engine's "dependency graph" is built from `Topic` prerequisite
data already on CKOs in the Knowledge Repository, not from embeddings or
vector search).

## Tests

Tests live under `apps/intelligence/tests/intelligence/`, matching every
other package in this codebase.
