# Evaluation Framework

> Interfaces and data models for evaluating AI-generated responses against
> the curriculum knowledge layer. **No scoring logic is implemented yet.**

---

## Table of Contents

1. [What this package is (and isn't) yet](#1-what-this-package-is-and-isnt-yet)
2. [Architecture](#2-architecture)
3. [Package layout](#3-package-layout)
4. [Metrics](#4-metrics)
5. [Rubrics](#5-rubrics)
6. [Scorer](#6-scorer)
7. [Reports](#7-reports)
8. [Benchmark](#8-benchmark)
9. [Validators](#9-validators)
10. [Worked example](#10-worked-example)
11. [What's deliberately not here](#11-whats-deliberately-not-here)
12. [Running the tests](#12-running-the-tests)

---

## 1. What this package is (and isn't) yet

`app/evaluation` defines the **contracts** the rest of the platform will use
to judge AI output quality: how curriculum-aligned a tutor answer is, how
much of a topic's learning outcomes an explanation covers, whether a
generated assessment item matches its declared difficulty, and so on.

Every abstract base class here (`BaseMetric`, `BaseScorer`,
`BaseReportGenerator`, `BaseBenchmarkRunner`) has **zero concrete
subclasses**. There is no LLM-as-judge call, no embedding similarity check,
no rule-based text matcher — none of that exists yet. What exists is the
shape everything downstream will plug into, mirroring how
`app.engine.llm.BaseLLM` defined the LLM provider contract before
`GemmaProvider` (or a real provider) filled it in.

The one place with real, deterministic behaviour is `validators/` — the
same kind of rule-based structural checking (not AI judgement) already used
throughout `app.knowledge.validators`.

---

## 2. Architecture

```
EvaluationInput                         (app.evaluation.models)
   │  response_text, prompt, capability, source_ckos, metadata
   │
   ▼
BaseMetric.evaluate(input)              (metrics/)     — ABC, no implementation
   │  → MetricResult                     one per MetricType:
   │                                       curriculum_alignment
   │                                       learning_outcome_coverage
   │                                       difficulty_alignment
   │                                       completeness
   │                                       groundedness
   │                                       factual_consistency
   ▼
BaseScorer.score(input, rubric)         (scorer/)      — ABC, no implementation
   │  combines MetricResults per Rubric criteria weights
   │  → RubricScore                      (rubrics/)     0-100 combined score
   ▼
BaseReportGenerator.generate(records)   (reports/)     — ABC, no implementation
   │  → EvaluationReport                 aggregates many EvaluationRecords
   ▲
   │  produced by running every case in a...
BaseBenchmarkRunner.run(benchmark)      (benchmark/)   — ABC, no implementation
      benchmark = named, versioned Benchmark of BenchmarkCases

validators/   — deterministic structural checks over all of the above
```

Dependency direction is strictly top-to-bottom / left-to-right — nothing in
`metrics/` or `rubrics/` imports from `scorer/`, `reports/`, or
`benchmark/`, so any of the later stages can be built independently.

---

## 3. Package layout

```
app/evaluation/
│
├── __init__.py              Top-level re-exports
├── models.py                EvaluationInput — shared by every subpackage
├── README.md                 This file
│
├── metrics/
│   ├── enums.py              MetricType
│   ├── models.py              MetricResult
│   └── base.py                 BaseMetric (ABC)
│
├── rubrics/
│   └── models.py              RubricCriterion, Rubric, CriterionScore, RubricScore
│
├── scorer/
│   └── base.py                BaseScorer (ABC)
│
├── reports/
│   ├── models.py               EvaluationReportStatus, EvaluationRecord, EvaluationReport
│   └── base.py                  BaseReportGenerator (ABC)
│
├── benchmark/
│   ├── models.py                BenchmarkCase, Benchmark
│   └── base.py                   BaseBenchmarkRunner (ABC)
│
└── validators/
    ├── rules.py                  Standalone structural rule functions
    └── registry.py                 EvaluationValidator
```

---

## 4. Metrics

`MetricType` enumerates exactly the six dimensions this milestone is meant
to support:

| Metric | What it will eventually check |
|---|---|
| `curriculum_alignment` | Does the response match the subject/topic/education level it claims to address? |
| `learning_outcome_coverage` | How many of the topic's `LearningOutcome`s does the response actually address? |
| `difficulty_alignment` | Does the response's cognitive demand match its declared `DifficultyLevel`? |
| `completeness` | Does the response cover the full scope of what was asked, or stop short? |
| `groundedness` | Is every claim traceable back to the attached `source_ckos`? |
| `factual_consistency` | Does the response contradict its own source content anywhere? |

`MetricResult` is the common, 0-100-scored output shape every future metric
implementation will return — `score`, an optional `explanation`, supporting
`evidence` excerpts, and a `metric_version` so results stay attributable to
the implementation that produced them even as metrics evolve.

`BaseMetric` is the ABC every future metric subclasses: one abstract
`metric_type` property, one abstract async `evaluate()` method.

---

## 5. Rubrics

A `Rubric` is a named, versioned set of `RubricCriterion`s, each tied to one
`MetricType` and carrying a `weight` (0-1). All of a rubric's criteria
weights must sum to 1.0 — enforced by `Rubric`'s own validator so a
malformed rubric can never be constructed, not just caught later.

Scoring one `EvaluationInput` against a `Rubric` produces a `RubricScore`:
one `CriterionScore` per criterion (`raw_score`, `weight`, `weighted_score`)
plus the combined `overall_score` on the 0-100 scale the task calls for.

```python
from app.evaluation.rubrics import Rubric, RubricCriterion
from app.evaluation.metrics import MetricType

rubric = Rubric(
    code="TUTOR-RESPONSE-V1",
    name="Tutor Response Quality",
    description="Scores a tutor explanation for curriculum fit and groundedness.",
    criteria=[
        RubricCriterion(
            code="C1", description="Aligned to the claimed subject/topic",
            metric_type=MetricType.CURRICULUM_ALIGNMENT, weight=0.4,
        ),
        RubricCriterion(
            code="C2", description="Every claim is grounded in the source CKO(s)",
            metric_type=MetricType.GROUNDEDNESS, weight=0.6,
        ),
    ],
)
```

---

## 6. Scorer

`BaseScorer.score(evaluation_input, rubric)` is the single abstract method a
future concrete scorer implements: run every metric a rubric's criteria
depend on, then combine the results into one `RubricScore`. No orchestration
logic exists yet — this is purely the seam a real implementation will fill.

---

## 7. Reports

`EvaluationRecord` — one evaluated response, its `MetricResult`s, and (if
scored) its `RubricScore`. `EvaluationReport` aggregates many records with
`average_score` and `pass_rate` convenience properties computed directly
from the records' rubric scores — no separate aggregation step required.
`BaseReportGenerator` is the ABC a future implementation will subclass to
control *how* records get grouped into reports (by capability, by subject,
by date range, ...).

---

## 8. Benchmark

A `Benchmark` is a named, versioned collection of `BenchmarkCase`s — gold
prompts (with an optional reference answer) tied to specific CKOs and,
optionally, a fixed rubric. `BaseBenchmarkRunner.run(benchmark, rubric=...)`
is the seam a future implementation fills to actually execute every case and
produce an `EvaluationReport` — think of it as a regression test suite for
AI response quality.

---

## 9. Validators

`EvaluationValidator` mirrors `app.knowledge.validators.registry.CKOValidator`'s
collect-all-errors pattern, but split into one rule set per root model since
the evaluation framework has several independent ones:

```python
from app.evaluation.validators import EvaluationValidator

EvaluationValidator.validate_rubric(rubric)              # -> list[str]
EvaluationValidator.validate_rubric_or_raise(rubric)      # raises ValueError

EvaluationValidator.validate_benchmark(benchmark)
EvaluationValidator.validate_report(report)
EvaluationValidator.validate_input(evaluation_input, require_grounding=True)
```

These check **shape**, never response *quality* — "does this rubric's
criteria weights sum to 1.0", not "is this a good explanation of
fractions". The latter is exactly what the not-yet-implemented metrics will
provide.

---

## 10. Worked example

Everything below runs today — it just doesn't *score* anything, because no
metric or scorer is implemented yet:

```python
from app.evaluation import EvaluationInput
from app.evaluation.benchmark import Benchmark, BenchmarkCase
from app.evaluation.metrics import MetricType
from app.evaluation.reports import EvaluationRecord, EvaluationReport
from app.evaluation.rubrics import CriterionScore, Rubric, RubricCriterion, RubricScore
from app.evaluation.validators import EvaluationValidator

# 1. Define what "good" looks like for tutor responses.
rubric = Rubric(
    code="TUTOR-RESPONSE-V1",
    name="Tutor Response Quality",
    description="Curriculum fit and groundedness for tutor explanations.",
    criteria=[
        RubricCriterion(code="C1", description="Curriculum-aligned",
                         metric_type=MetricType.CURRICULUM_ALIGNMENT, weight=0.4),
        RubricCriterion(code="C2", description="Grounded in source content",
                         metric_type=MetricType.GROUNDEDNESS, weight=0.6),
    ],
)
EvaluationValidator.validate_rubric_or_raise(rubric)

# 2. Describe what's being evaluated.
evaluation_input = EvaluationInput(
    response_text="A fraction represents a part of a whole...",
    prompt="Explain what a fraction is to a P5 learner.",
    capability="tutor",
)
EvaluationValidator.validate_input_or_raise(evaluation_input)

# 3. (Future) a BaseScorer subclass would produce this automatically —
#    constructed by hand here purely to show the shape:
rubric_score = RubricScore(
    rubric_code=rubric.code,
    overall_score=87.0,
    criterion_scores=[
        CriterionScore(criterion_code="C1", metric_type=MetricType.CURRICULUM_ALIGNMENT,
                        raw_score=90.0, weight=0.4, weighted_score=36.0),
        CriterionScore(criterion_code="C2", metric_type=MetricType.GROUNDEDNESS,
                        raw_score=85.0, weight=0.6, weighted_score=51.0),
    ],
)

# 4. Aggregate into a report.
report = EvaluationReport(
    title="Tutor spot-check — 2026-07-17",
    rubric_code=rubric.code,
    records=[
        EvaluationRecord(
            input_summary="Explain fractions to a P5 learner",
            capability="tutor",
            rubric_score=rubric_score,
        ),
    ],
)
EvaluationValidator.validate_report_or_raise(report)
print(report.average_score)   # 87.0

# 5. (Future) a Benchmark ties many such cases together for repeatable runs.
benchmark = Benchmark(
    code="TUTOR-SMOKE-V1",
    name="Tutor smoke-test cases",
    description="A handful of representative tutor prompts across subjects.",
    cases=[
        BenchmarkCase(case_id="B1", prompt="Explain what a fraction is.",
                       capability="tutor", rubric_code=rubric.code),
    ],
)
EvaluationValidator.validate_benchmark_or_raise(benchmark)
```

---

## 11. What's deliberately not here

| Not implemented | Why |
|---|---|
| Any concrete `BaseMetric` subclass | No AI logic yet — this milestone is contracts only. |
| Any concrete `BaseScorer` subclass | Same reason; needs metrics to exist first. |
| Any concrete `BaseReportGenerator` / `BaseBenchmarkRunner` | Same reason. |
| Embeddings or vector search of any kind | Out of scope for this milestone entirely. |
| RAG / retrieval | Out of scope for this milestone entirely. |
| Wiring into `app.engine` or the API routes | Evaluation is designed to run against recorded responses independently of the live request path; wiring is a later milestone. |

---

## 12. Running the tests

```sh
cd apps/intelligence

pytest tests/evaluation/ -v
pytest tests/evaluation/ --cov=app/evaluation --cov-report=term-missing
```
