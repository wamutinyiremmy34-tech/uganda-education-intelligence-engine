# Quality Assurance

Scoring, gating, confidence labelling, human review, and reporting for
generated Knowledge Objects. Built to serve the Knowledge Acquisition
Platform's "Quality Validation" and "Human Review" pipeline stages (see
`app/acquisition/README.md`), but deliberately decoupled from it — see
"Design boundary" below.

## The four required scores

Every generated Knowledge Object receives, via `QualityScorer`:

| Score                  | Computed from                                                              |
|--------------------------|-------------------------------------------------------------------------------|
| `extraction_score`      | Fraction of pages with actual content, penalised by extraction warnings       |
| `classification_score`  | Fraction of curriculum metadata fields detected (not `UNKNOWN`)              |
| `metadata_score`        | Fraction of topic blocks that produced a valid CKO, bonused for richness (learning outcomes / assessment items present) |
| `overall_score`         | Weighted average (30% extraction, 30% classification, 40% metadata)          |

Every calculation is deterministic arithmetic over already-known signals
— no LLM calls, no ML.

## Configurable approval thresholds

`ApprovalThresholds` (all four scores have an independently configurable
minimum, defaulting to 70 overall / 60 each dimension) is passed into
every scoring/gating call — nothing is hardcoded. `QualityGate.evaluate()`
computes the score and reports human-readable `reasons` for any threshold
the job fell short of, for a reviewer to see alongside the raw numbers.

## Design boundary: why this package doesn't import `app.pipeline` or `app.knowledge.generator`

`QualityScoringInput` is built from plain, named signals
(`ExtractionSignals`, `ClassificationSignals`, `MetadataSignals`) —
**not** from `app.pipeline.PipelineResult` or
`app.knowledge.generator.DocumentGenerationResult` directly. This is a
deliberate Dependency Inversion choice: `app.quality` stays independently
testable and reusable by any future producer of these signals, rather
than being tightly coupled to one pipeline's exact result shapes.
Translating a real `PipelineResult`/`DocumentGenerationResult` into
`QualityScoringInput` is `app.acquisition`'s job — the specific consumer
adapts to this reusable layer, not the other way around. See
`app/acquisition/processing/` for that translation.

## Relationship to existing validation

- **`app.knowledge.validators.CKOValidator`** and
  **`app.knowledge.generator.validator.GenerationValidator`** (untouched):
  structural CKO correctness — duplicate codes, unknown learning-outcome
  references, Pydantic field constraints. These already run *during*
  generation, before a CKO can even exist.
- **`app.quality.validators.QualityGate`**: never inspects CKO structure.
  It interprets an already-computed `QualityScore` against
  `ApprovalThresholds` and explains the verdict. A CKO that is
  structurally perfect can still score low here (e.g. a document that
  extracted with many warnings), and vice versa.

## Human review

`app.quality.review` mirrors `app.learning`'s session/progress pattern:
`ReviewRecord` (append-only), `BaseReviewRepository` +
`InMemoryReviewRepository`, and `ReviewService` (`submit_review`,
`get_history`, `get_latest`). A review's `quality_score` field carries the
`QualityScore` the reviewer saw, so review history stays self-contained
even if scoring weights change later.

## Reporting

`QualityReportBuilder.build(scores)` aggregates a list of `QualityScore`s
into a `QualitySummaryReport` (pass/fail counts, average of each of the
four scores) — used by the Knowledge Acquisition Platform's batch
reporting (see `app/acquisition/reports/`).

## Directory map

| Directory     | Contents                                                          |
|----------------|----------------------------------------------------------------------|
| `scoring/`     | `QualityScoringInput` + signal models, `ApprovalThresholds`, `QualityScore`, `BaseQualityScorer`/`QualityScorer` |
| `validators/`  | `BaseQualityGate`/`QualityGate`, `QualityGateResult`                  |
| `confidence/`  | `ConfidenceLevel`, `ConfidenceClassifier`                              |
| `review/`      | `ReviewDecision`, `ReviewRecord`, repository, `ReviewService`          |
| `reports/`     | `QualitySummaryReport`, `QualityReportBuilder`                         |

## What this milestone does not do

No LLM calls, no ML-based quality assessment, no tutoring/CBT logic.
Nothing here decides what should happen to a job as a *result* of its
score (e.g. auto-rejecting a low-scoring job) — every generated job still
reaches human review regardless of its score; the score and gate reasons
are information *for* the reviewer, not an automated gatekeeper. That
policy decision belongs to `app.acquisition`, the consumer.

## Tests

Tests live under `apps/intelligence/tests/quality/`, matching every other
package in this codebase.
