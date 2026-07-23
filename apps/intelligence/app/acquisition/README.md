# Knowledge Acquisition Platform (KAP)

Document ingestion, orchestrated end to end:

```text
Upload                   — PDF / DOCX / TXT / Markdown, persisted by BaseUploadRegistry (HTTP) or already on disk
  │
  ▼
Validation            — file-level checks (size, format) + file-checksum duplicate detection
  │
  ▼
Classification         — pre-extraction format/type hint from the filename
  │
  ▼
Extraction              ┐
Cleaning                 │  one call to app.pipeline.services.PipelineService
Curriculum Detection    ┘  (NOT reimplemented — see "Reused, not rebuilt" below)
  │
  ▼
Knowledge Object Generation  — app.knowledge.generator.CKOGenerator (NOT reimplemented)
  │
  ▼
CKO Duplicate Check      — exact-checksum + near-duplicate (text similarity) against the Knowledge Repository
  │
  ▼
Quality Validation      — app.quality (scoring + gate; see app/quality/README.md)
  │
  ▼
Human Review OR Auto-Publish  — approve/reject/request changes, or auto-advance on a passing quality score
  │
  ▼
Repository               — approved CKOs are saved via app.knowledge.repository
  │
  ▼
Embedding + ChromaDB Indexing  — RetrievalService.index_cko(), via mark_embedded()
```

## Reused, not rebuilt

This task's own constraint ("do not implement new AI reasoning") lines up
exactly with what already existed before this milestone:
**Extraction, Cleaning, and Curriculum Detection were already
deterministic, non-ML pipeline stages in `app.pipeline`**, and **Knowledge
Object Generation already existed in `app.knowledge.generator`**. This
package's job is the acquisition *workflow* around them — upload,
file-level validation, pre-extraction classification, lifecycle tracking,
batch processing, duplicate detection, quality scoring, and human
review — not a second implementation of extraction/cleaning/detection/
generation:

- **`AcquisitionProcessor.process()`** calls
  `PipelineService.process_file()` **once** — that single call already
  chains Extraction, Cleaning, and Curriculum Detection (see
  `app/pipeline/services/pipeline_service.py`). This package models those
  three as separate `LifecycleState`s for tracking purposes, but does not
  run them separately.
- **`CKOGenerator.generate()`** (unmodified, untouched) performs Knowledge
  Object Generation from the `IntermediateDocument` `PipelineService`
  produced.
- **`KnowledgeRepository.save()`** (unmodified, untouched;
  `InMemoryKnowledgeRepository` by default) performs the Repository step,
  called once a job is `approve()`d.

- **`RetrievalService.index_cko()`** (unmodified, untouched) performs the
  Embedding Generation -> ChromaDB steps, called from `mark_embedded()`
  when a `RetrievalService` is injected (see "Lifecycle" below) — a later
  milestone was explicitly permitted to wire this connection, once the
  Retrieval Layer itself was no longer off-limits. The Tutor Skill remains
  untouched and is never called from this package.

## Lifecycle

Eleven states, exactly as specified:

```text
UPLOADED → VALIDATED → EXTRACTED → CLEANED → DETECTED → GENERATED
  → PENDING_REVIEW → APPROVED → EMBEDDED → PUBLISHED → ARCHIVED
```

`LifecycleStateMachine` enforces this as a directed graph
(`app/acquisition/models/lifecycle.py`): every stage before `APPROVED` is
strictly linear (each pipeline stage must complete in order); from
`APPROVED` onward, `ARCHIVED` is reachable from `APPROVED`, `EMBEDDED`, or
`PUBLISHED` directly — a document can be retired at any point after
approval, not only at the end of an assembly line. Calling
`AcquisitionProcessor`/`AcquisitionService` with an invalid transition
raises `InvalidTransitionError`.

**No twelfth "REJECTED" state exists** — the task specifies exactly these
eleven. A job that fails validation, extraction, or generation simply
never advances past its last successfully completed state; the failure
reason is recorded on `AcquisitionJob.errors`. A job a human reviewer
rejects stays at `PENDING_REVIEW`; the rejection itself is recorded in
`app.quality.review`'s review history (`ReviewDecision.REJECTED`), not by
moving the job to a dead-end state.

**`EMBEDDED` now performs real indexing.** `mark_embedded()` accepts an
optional `RetrievalService` (constructor-injected on `AcquisitionProcessor`)
and, when one is provided, calls `index_cko()` for every CKO the job
generated — the pipeline's "Embedding Generation -> ChromaDB" steps,
genuinely wired now that a milestone was explicitly permitted to touch
Retrieval. Without an injected `RetrievalService` (the default), this
method only advances the lifecycle enum, preserving the original
behaviour for callers that don't need real indexing. `PUBLISHED` remains
state-only — no separate "publication" system exists yet to wire it to.

## Quality Validation and Human Review

Every job that reaches `GENERATED` gets scored via `app.quality`
(`QualityGate.evaluate()`), regardless of whether the score passes its
configured `ApprovalThresholds` — the score and any shortfall `reasons`
are attached to the job (`AcquisitionJob.quality_score`, `warnings`) for
the human reviewer to see, never used to silently block a job from
reaching `PENDING_REVIEW`. See `app/quality/README.md` for how the four
scores are computed and how `app.acquisition` translates its own
`PipelineResult`/`DocumentGenerationResult` into the signals
`app.quality` scores (`_extraction_signals`/`_classification_signals`/
`_metadata_signals` in `processing/processor.py`) — `app.quality` itself
never imports `app.pipeline` or `app.knowledge.generator`.

`AcquisitionProcessor.approve()`/`reject()`/`request_changes()` record a
`ReviewRecord` via `app.quality.review.ReviewService`; only `approve()`
advances the lifecycle (to `APPROVED`) and triggers the Repository step.

## Batch processing

`AcquisitionService` supports:

- **Single file** — `ingest_file(path)`
- **Multiple files** — `ingest_files([path, ...])`
- **Folder ingestion** — `ingest_folder(folder, pattern="*")`
- **Progress reporting** — `get_batch_progress(batch_id)` →
  `BatchProgress` (total / completed / failed / in-progress / percent)
- **Job status** — `get_job(job_id)` → `AcquisitionJob`

Batch methods drive an injected `BaseJobQueue`
(`InMemoryJobQueue` — a plain `deque`, no Celery/Redis): every path is
enqueued first, then drained synchronously. A future milestone could
implement `BaseJobQueue` against a real task broker and have an async
worker pull from the same queue, without changing `AcquisitionService` —
this milestone's queue exists to make that swap possible later, not to
provide real concurrency now.

## Duplicates

Two independent layers, at two different pipeline stages:

- **File-checksum duplicates** — `app.acquisition.upload.compute_checksum()`
  (streamed SHA-256) + `ChecksumDuplicateDetector`, checked during
  `process()` right after upload, before extraction ever runs: a checksum
  match with any already-ingested job stops the new job at `UPLOADED`
  with an error naming the original job. Jobs that later `is_failed`
  (never reached `GENERATED`) are excluded from this check — a failed
  job's checksum must not permanently block re-ingesting the same file
  (see "Retry" below).
- **CKO-content duplicates** — `app.acquisition.validation.cko_duplicates.
  ContentSimilarityDuplicateDetector`, checked during `process()` right
  after CKO generation, before `GENERATED`: every newly generated CKO is
  compared (via its `to_retrieval_text()`) against every CKO already in
  the Knowledge Repository and its own siblings from the same document.
  An **exact** content match (same SHA-256 of retrieval text) stops the
  job with an error, mirroring the file-checksum policy. A **near**
  match — `difflib.SequenceMatcher` ratio ≥ 0.85 by default, no
  embeddings, no new dependency — is recorded as a non-fatal warning on
  the job for the human reviewer to judge.
- **Duplicate reporting** — `DuplicateReportBuilder` /
  `AcquisitionService.get_duplicate_report()` for file-checksum groups;
  `AcquisitionStatisticsBuilder` (see "Statistics" below) folds both
  file-checksum and CKO near-duplicate counts into one admin-facing view.

## Retry

`AcquisitionService.retry_job(job_id)` re-runs a failed job's original
upload path through `process()` again, as a **new** job — the failed job
itself is immutable history, never rewritten in place. Raises
`JobNotFoundError` for an unknown id, `ValueError` if the job did not
actually fail (nothing to retry). Works correctly with the file-checksum
duplicate check above precisely because failed jobs are excluded from it.

## Fully automatic ingestion

`ingest_file_auto`/`ingest_files_auto`/`ingest_folder_auto` wrap the
methods above: after ingestion, any job that reached `PENDING_REVIEW`
with a **passing** quality score is auto-approved and auto-embedded
(reusing `approve_job`/`mark_embedded` verbatim) — the fully automatic
Extract → Clean → Detect → Generate → Store → Embed → Index pipeline. A
job that fails outright, or passes `GENERATED` but fails its quality
gate, is left at whatever state it reached for a human to review —
auto-publishing never overrides a failing quality score. `POST
/knowledge/process`/`/batch` (see `app/api/v1/README.md`) use these
methods; the manual `ingest_file`/`ingest_files`/`ingest_folder` +
`approve_job`/`reject_job` path remains available for callers that want
the human-review gate.

## Statistics

`AcquisitionStatisticsBuilder` (`app/acquisition/reports/statistics.py`)
aggregates every known job into one `AcquisitionStatistics` snapshot:
documents processed, CKOs generated, subjects/classes detected (from
generated CKOs' curriculum placement), file-checksum duplicate groups,
CKO near-duplicate findings, a quality-score distribution (reusing
`app.quality`'s `QualityReportBuilder` — not reimplemented), embedded vs
not-yet-embedded CKO counts, and failed documents with their errors.
`AcquisitionService.get_statistics()` exposes it; `GET
/knowledge/statistics` serves it over HTTP.

## Directory map

| Directory | Contents |
|---|---|
| `models/` | `LifecycleState`/`LifecycleStateMachine`, `AcquisitionJob`, `UploadedDocument`, `BatchJob`, `BatchProgress` |
| `upload/` | `compute_checksum`, `BaseUploader`/`FilesystemUploader`, `BaseUploadRegistry`/`FilesystemUploadRegistry` (persists HTTP-uploaded bytes) |
| `validation/` | `BaseUploadValidator`/`UploadValidator`, `BaseDuplicateDetector`/`ChecksumDuplicateDetector`, `BaseCKODuplicateDetector`/`ContentSimilarityDuplicateDetector` |
| `classification/` | `BaseDocumentClassifier`/`FilenameDocumentClassifier` |
| `jobs/` | `BaseJobRepository`/`InMemoryJobRepository`, exceptions |
| `queue/` | `BaseJobQueue`/`InMemoryJobQueue` |
| `processing/` | `AcquisitionProcessor` — the single-job pipeline orchestrator |
| `reports/` | `BatchProgressReportBuilder`, `DuplicateReportBuilder`, `AcquisitionStatisticsBuilder` |
| `services/` | `AcquisitionService` — the public batch/status/retry/auto-publish facade |

## Future scalability

- **Storage**: `FilesystemUploader` registers files already on disk; a
  future uploader could persist bytes to S3/blob storage behind the same
  `BaseUploader` interface.
- **Queueing**: `BaseJobQueue` is deliberately narrow (enqueue/dequeue/
  size/is_empty) so a Celery- or Redis-backed implementation is a drop-in
  swap, enabling real async/parallel batch processing without touching
  `AcquisitionService`.
- **Repository backend**: `AcquisitionProcessor` depends on
  `KnowledgeRepository` (the existing interface) — swapping
  `InMemoryKnowledgeRepository` for `FilesystemKnowledgeRepository` (both
  already exist) requires no change here.
- **Publishing**: `PUBLISHED` remains a ready lifecycle seam for a future
  milestone to wire real publication behind (`EMBEDDED` is now wired to
  real Retrieval indexing — see "Lifecycle" above).

## Tests

Tests live under `apps/intelligence/tests/acquisition/`, matching every
other package in this codebase.
