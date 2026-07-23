# Domain Layer

Reusable domain models and enums shared across the platform, organized as
the task specifies: `subjects/`, `education_levels/`, `competency/`,
`curriculum/`, `assessment/`, `question_types/`, `grading/`, `learning/`.

## Purpose

Before this milestone, curriculum-domain concepts (`SubjectArea`,
`EducationLevel`, `Competency`, `Curriculum`/`Subject`/`Topic`,
`LearningOutcome`, `AssessmentItem`) already lived in
`app.knowledge.schemas` — built, validated, and used extensively by the
Knowledge Repository, Retrieval Layer, AI Orchestrator, and Tutor Skill
milestones. This package gives those concepts a **platform-wide name**
(`app.domain`) that doesn't presuppose a caller cares about CKOs
specifically, without duplicating or forking their definitions.

## Relationship to `app.knowledge.schemas`

**Every submodule below that models a concept already owned by
`app.knowledge.schemas` re-exports it rather than redefining it:**

| Domain submodule                | Re-exports from                                | 
|----------------------------------|------------------------------------------------|
| `subjects`                       | `app.knowledge.schemas.enums.SubjectArea`       |
| `education_levels`                | `app.knowledge.schemas.enums.EducationLevel`, `app.knowledge.schemas.curriculum.EducationLevelInfo` |
| `competency`                      | `app.knowledge.schemas.enums.CompetencyType`, `app.knowledge.schemas.curriculum.Competency` |
| `curriculum`                      | `app.knowledge.schemas.curriculum.{Curriculum, Subject, Topic, LearningOutcome}` |
| `assessment` (`AssessmentItem`, `AssessmentItemType`) | `app.knowledge.schemas.content.AssessmentItem`, `app.knowledge.schemas.enums.AssessmentItemType` |
| `question_types`                  | `AssessmentItemType`, aliased as `QuestionType` |

This is a deliberate architectural trade-off: in an idealized Clean
Architecture built from scratch, `app.knowledge.schemas` would depend
*downward* on `app.domain`, not the other way around. But
`app.knowledge.schemas` already exists, is extensively tested, and is
consumed by four other milestones — inverting that dependency here would
mean modifying a large surface of unrelated, already-shipped code, which
this task explicitly rules out ("do not modify unrelated modules"). Every
re-export module says so explicitly in its own docstring. A future
refactor could invert the dependency if the team decides `app.domain`
should be the physical home of these types; that is out of scope here.

## What's genuinely new here (no prior model existed)

- **`assessment.AssessmentFormat`** — *why* an assessment is being taken
  (diagnostic/formative/summative/practice), independent of *what shape*
  an individual question takes (`AssessmentItemType`). Needed by future
  CBT/Marking skills; didn't exist anywhere before.
- **`grading.GradeBand` / `GradingScale`** — structural definition of a
  named set of score ranges (e.g. a pass/fail threshold, Uganda's UNEB
  Division system). `GradingScale.band_for_score()` is a pure range
  lookup over the scale's own declared data — not grading logic; nothing
  here decides what a learner's actual grade *should be*.
- **`learning.LearningObjective`** — a lighter-weight, session-scoped
  "what is this learner working towards" concept, distinct from
  `LearningOutcome` (which is owned by a curriculum `Topic` and only
  exists where a CKO author wrote one). May optionally reference a
  `LearningOutcome` via `source_learning_outcome_code`, or stand alone.
  This is the model `app.learning`'s `SessionContext` uses to track
  current objectives — see `app/learning/README.md`.

## What this milestone does not do

No business logic anywhere in this package: `GradingScale.band_for_score`
looks up a range, it doesn't decide a grade; `AssessmentFormat` names a
category, it doesn't choose one. Deciding how a learner is actually
graded, planned for, or assessed is reserved for future skill
implementations (Marking, CBT, Lesson Planning), exactly as prior
milestones (Evaluation Framework, AI Orchestrator) deferred their own
scoring/execution logic.

## Tests

Tests live under `apps/intelligence/tests/domain/`, matching every other
package in this codebase — `pyproject.toml`'s `testpaths = ["tests"]`
expects tests outside `app/`.
