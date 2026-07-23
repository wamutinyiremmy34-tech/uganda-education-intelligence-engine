# Knowledge Layer — Canonical Knowledge Object (CKO)

> The single source of truth for every piece of educational knowledge in the UEIE platform.

---

## Table of Contents

1. [What is a Canonical Knowledge Object?](#1-what-is-a-canonical-knowledge-object)
2. [Why UEIE uses CKOs](#2-why-ueie-uses-ckos)
3. [CKO Structure](#3-cko-structure)
4. [How CKOs support Tutoring, Assessment, and Retrieval](#4-how-ckos-support-tutoring-assessment-and-retrieval)
5. [Package layout](#5-package-layout)
6. [Quick-start examples](#6-quick-start-examples)
7. [Validation rules reference](#7-validation-rules-reference)
8. [Sample fixtures](#8-sample-fixtures)
9. [Running the tests](#9-running-the-tests)
10. [Curriculum versioning](#10-curriculum-versioning)

---

## 1. What is a Canonical Knowledge Object?

A **Canonical Knowledge Object (CKO)** is the UEIE platform's single authoritative, self-contained representation of one coherent piece of educational knowledge.

Think of a CKO as a structured, machine-readable textbook topic that carries everything needed to teach, test, and retrieve that topic:

| What it is | What it is NOT |
|---|---|
| One coherent concept, topic, or procedure | An entire chapter or course |
| Self-contained — readable without sibling CKOs | A raw document or PDF page |
| Version-controlled with lifecycle status | An ephemeral cache entry |
| Validated against the Ugandan NCDC curriculum | A generic knowledge base record |

Every CKO is rooted in the Ugandan curriculum — it knows which grade, subject, and topic it belongs to — and carries its own assessment items so it can be used for tutoring and testing without any additional lookups.

---

## 2. Why UEIE uses CKOs

### The problem CKOs solve

Without a canonical knowledge layer, a platform like UEIE would face three hard problems:

1. **Consistency** — the tutor, the assessment engine, and the RAG retriever would each describe the same concept differently, leading to contradictory explanations.
2. **Traceability** — it would be impossible to say "this answer came from page 42 of the P5 Mathematics syllabus" because content would float freely with no provenance.
3. **Reusability** — content produced for tutoring could not automatically feed assessment generation or semantic search without manual reformatting.

### How CKOs solve them

| Problem | CKO solution |
|---|---|
| Consistency | One object, one definition, one source of truth for all subsystems |
| Traceability | `CKOMetadata` carries `source`, `source_page`, `curriculum_code`, `created_by`, and a semantic version |
| Reusability | `to_retrieval_text()` produces embedding-ready text; `assessment_items` provides ready-made questions |

### Alignment with the Uganda NCDC curriculum

Every CKO is placed within:
- A named `Curriculum` (e.g. *Uganda Primary School Curriculum 2018*)
- A specific `Subject` at an `EducationLevel` (e.g. *Mathematics P5*)
- A `Topic` with `LearningOutcomes` and `Competencies` drawn from the NCDC framework

This means every explanation and every question is curriculum-aligned by construction.

---

## 3. CKO Structure

```
CanonicalKnowledgeObject
│
├── metadata          CKOMetadata
│   ├── id            UUID — globally unique
│   ├── version       Semantic version (MAJOR.MINOR.PATCH)
│   ├── schema_version CKO schema version
│   ├── status        draft | under_review | approved | published | deprecated
│   ├── created_at / updated_at
│   ├── created_by    Author or system identifier
│   ├── source        Source document title / URL
│   ├── source_page   Page / section reference
│   ├── curriculum_code  NCDC code, e.g. "P5-MTH-003"
│   ├── tags          Free-form labels
│   ├── language      BCP-47 code, default "en"
│   └── is_verified   True when reviewed by a subject-matter expert
│
├── status            CKOStatus (lifecycle)
│
├── curriculum        Curriculum
│   ├── code          e.g. "UG-PRI-2018"
│   ├── name          Official curriculum title
│   ├── authority     Issuing body (Uganda NCDC)
│   └── year          Publication year
│
├── subject           Subject
│   ├── code          e.g. "MTH-P5"
│   ├── subject_area  SubjectArea enum
│   ├── education_level  EducationLevelInfo
│   │   ├── level     primary | lower_secondary | upper_secondary | …
│   │   ├── grade_or_year  "P5", "S2", …
│   │   └── term      "Term 1", …
│   └── topics        list[Topic]
│
├── topic             Topic  (the specific topic this CKO covers)
│   ├── code
│   ├── name
│   ├── difficulty    DifficultyLevel (Bloom's band)
│   ├── estimated_hours
│   ├── learning_outcomes  list[LearningOutcome]
│   │   ├── code
│   │   ├── statement (action-verb form)
│   │   └── bloom_level
│   └── prerequisite_topic_codes
│
├── competencies      list[Competency]
│   ├── code
│   ├── description
│   ├── competency_type  knowledge | skill | attitude | value
│   └── bloom_level
│
├── knowledge_content  list[KnowledgeContent]   ← the educational body
│   ├── content_type   concept | procedure | worked_example | summary | …
│   ├── title
│   ├── body           Markdown text
│   ├── worked_examples  list[str] (required for WORKED_EXAMPLE type)
│   ├── key_terms
│   └── media_references
│
├── assessment_items  list[AssessmentItem]
│   ├── code
│   ├── question
│   ├── item_type      multiple_choice | true_false | short_answer | …
│   ├── difficulty     DifficultyLevel
│   ├── options        list[str] (for MCQ / T-F)
│   ├── correct_answer
│   ├── explanation
│   ├── marks
│   ├── learning_outcome_codes  (must reference codes in topic.learning_outcomes)
│   └── hints          list[str]
│
├── overall_difficulty  DifficultyLevel
└── related_cko_ids   list[str]
```

---

## 4. How CKOs support Tutoring, Assessment, and Retrieval

### Tutoring

The AI tutor reads `knowledge_content` blocks in order.  
- `ContentType.CONCEPT` → introduces and explains the idea  
- `ContentType.WORKED_EXAMPLE` → demonstrates the procedure step by step  
- `ContentType.SUMMARY` → consolidates key points  

`key_terms` feed the vocabulary scaffold; `prerequisite_knowledge` tells the tutor what to check before starting.

```python
for block in cko.knowledge_content:
    tutor.explain(block.body, key_terms=block.key_terms)
    for example in block.worked_examples:
        tutor.demonstrate(example)
```

### Assessment

`assessment_items` are ready to use without generation.  
Every item already has:
- A validated `correct_answer` (MCQ answers are guaranteed to be in `options`)
- A full `explanation` for post-answer feedback
- `learning_outcome_codes` so the assessment engine can report per-outcome mastery
- Progressive `hints` for adaptive scaffolding

```python
for item in cko.assessment_items:
    result = assessment_engine.present(item)
    mastery_tracker.record(
        outcome_codes=item.learning_outcome_codes,
        correct=result.is_correct,
    )
```

### RAG / Semantic Retrieval

`to_retrieval_text()` returns a single Markdown string with clear section headers — ready to chunk and embed.

```python
text = cko.to_retrieval_text()
# Returns:
# # Mathematics — Primary Five | P5 | Fractions
#
# ## What is a Fraction?
# A **fraction** represents a part of a whole...
#
# ## Adding Fractions with the Same Denominator
# ...
# ### Worked Example
# ...

chunks = text_splitter.split(text)
embeddings = embed(chunks)
vector_store.upsert(cko_id=cko.cko_id, chunks=chunks, embeddings=embeddings)
```

The `metadata.curriculum_code` and `subject.subject_area` are stored as vector metadata filters so the retriever can scope queries to the correct grade and subject.

---

## 5. Package layout

```
app/knowledge/
│
├── __init__.py              Top-level re-exports
│
├── schemas/
│   ├── enums.py             StrEnum vocabulary: EducationLevel, SubjectArea,
│   │                          DifficultyLevel, ContentType, AssessmentItemType,
│   │                          CompetencyType, CKOStatus, Language
│   ├── metadata.py          CKOMetadata — provenance and versioning
│   ├── curriculum.py        Curriculum, Subject, EducationLevelInfo,
│   │                          Topic, LearningOutcome, Competency
│   ├── content.py           KnowledgeContent, AssessmentItem
│   ├── cko.py               CanonicalKnowledgeObject (root model)
│   └── __init__.py          Public re-exports
│
├── validators/
│   ├── rules.py             11 standalone rule functions
│   ├── registry.py          CKOValidator — collects all violations before raising
│   └── __init__.py
│
└── objects/
    ├── factory.py           CKOBuilder (fluent) + CKORepository (in-memory store)
    ├── __init__.py
    └── samples/             5 curriculum-aligned JSON fixtures
        ├── mathematics_p5_fractions.json
        ├── english_p6_comprehension.json
        ├── science_p5_photosynthesis.json
        ├── social_studies_p6_uganda_geography.json
        └── ict_s1_introduction_to_computers.json
```

---

## 6. Quick-start examples

### Load all sample fixtures

```python
from pathlib import Path
from app.knowledge.objects import CKORepository

repo = CKORepository.from_directory(
    Path("app/knowledge/objects/samples")
)

print(len(repo))          # 5
for cko in repo.list_all():
    print(cko.display_title)

# Mathematics — Primary Five | P5 | Fractions
# English Language — Primary Six | P6 | Reading Comprehension
# Science — Primary Five | P5 | Photosynthesis
# Social Studies — Primary Six | P6 | Physical and Administrative Geography of Uganda
# Information and Communications Technology — Senior One | S1 | Introduction to Computers
```

### Filter by subject or level

```python
maths = repo.filter_by_subject_area("mathematics")
primary = repo.filter_by_education_level("primary")   # 4 CKOs
secondary = repo.filter_by_education_level("lower_secondary")  # 1 CKO (ICT S1)
```

### Build a CKO programmatically

```python
from app.knowledge.objects import CKOBuilder
from app.knowledge.schemas import (
    Curriculum, Subject, EducationLevelInfo, Topic, LearningOutcome,
    Competency, KnowledgeContent, AssessmentItem,
    EducationLevel, SubjectArea, DifficultyLevel, ContentType,
    CompetencyType, AssessmentItemType,
)

curriculum = Curriculum(
    code="UG-PRI-2018",
    name="Uganda Primary School Curriculum",
    authority="Uganda NCDC",
    year=2018,
)

topic = Topic(
    code="T-001",
    name="Fractions",
    description="Understanding and operating on fractions.",
    difficulty=DifficultyLevel.APPLY,
    learning_outcomes=[
        LearningOutcome(
            code="LO-001",
            statement="Add fractions with the same denominator.",
            bloom_level=DifficultyLevel.APPLY,
        )
    ],
)

cko = (
    CKOBuilder()
    .with_metadata(version="1.0.0", created_by="ncdc-author")
    .with_curriculum(curriculum)
    .with_subject(
        Subject(
            code="MTH-P5",
            name="Mathematics — Primary Five",
            subject_area=SubjectArea.MATHEMATICS,
            education_level=EducationLevelInfo(
                level=EducationLevel.PRIMARY,
                grade_or_year="P5",
            ),
            description="P5 Mathematics: fractions, geometry, measurement.",
            topics=[topic],
        )
    )
    .with_topic(topic)
    .with_competencies([
        Competency(
            code="MTH-P5-C1",
            description="Apply fraction operations to real-world problems.",
            competency_type=CompetencyType.SKILL,
            bloom_level=DifficultyLevel.APPLY,
        )
    ])
    .with_knowledge_content([
        KnowledgeContent(
            content_type=ContentType.CONCEPT,
            title="Adding Fractions",
            body="When fractions share the same denominator, add only the numerators.",
        )
    ])
    .with_difficulty(DifficultyLevel.APPLY)
    .build()         # runs CKOValidator before returning
)

print(cko.cko_id)            # auto-generated UUID
print(cko.display_title)     # Mathematics — Primary Five | P5 | Fractions
print(cko.to_retrieval_text()[:120])
```

### Validate an existing CKO

```python
from app.knowledge.validators import CKOValidator

errors = CKOValidator.validate(cko)        # list[str], empty = valid
CKOValidator.validate_or_raise(cko)        # raises ValueError with full bullet list
```

### Round-trip to/from JSON

```python
import json

# Serialise
json_str = cko.model_dump_json(indent=2)

# Deserialise
from app.knowledge.schemas import CanonicalKnowledgeObject
restored = CanonicalKnowledgeObject.model_validate_json(json_str)
assert restored.cko_id == cko.cko_id
```

---

## 7. Validation rules reference

Validation happens at two levels.

### Pydantic model-level (always runs on construction)

| Model | Rule |
|---|---|
| `CKOMetadata` | `version` and `schema_version` must match `^\d+\.\d+\.\d+$` |
| `CKOMetadata` | `updated_at` must not precede `created_at` |
| `CKOMetadata` | `tags` are deduplicated and lowercased automatically |
| `Topic` | `learning_outcomes` codes must be unique within the topic |
| `Subject` | `topics` codes must be unique within the subject |
| `AssessmentItem` | MCQ: `options` ≥ 2; `correct_answer` must be one of the options |
| `AssessmentItem` | TRUE_FALSE: `options` must be exactly `["True", "False"]` |
| `CanonicalKnowledgeObject` | `competencies` must have ≥ 1 entry |
| `CanonicalKnowledgeObject` | `knowledge_content` must have ≥ 1 entry |
| `CanonicalKnowledgeObject` | `competencies` codes must be unique |
| `CanonicalKnowledgeObject` | `assessment_items` codes must be unique |
| `CanonicalKnowledgeObject` | Every `item.learning_outcome_codes` must exist in `topic.learning_outcomes` |

### CKOValidator registry-level (run explicitly via `CKOValidator.validate()`)

`CKOValidator` runs 11 standalone rules from `validators/rules.py` and **collects all violations** before raising, so you see the complete error list in one call:

```python
errors = CKOValidator.validate(cko)
# [
#   "'metadata.version' must be a semantic version; got 'INVALID'",
#   "KnowledgeContent 'My Block' has an empty body.",
# ]
```

Call `CKOValidator.validate_or_raise(cko)` from the builder or the import pipeline to enforce integrity at the point of creation.

---

## 8. Sample fixtures

Five production-quality JSON fixtures are provided in `objects/samples/`. Each covers a different Ugandan curriculum subject and education level.

| File | CKO ID | Subject | Level | Topic |
|---|---|---|---|---|
| `mathematics_p5_fractions.json` | `cko-mth-p5-001` | Mathematics | P5 Primary | Fractions |
| `english_p6_comprehension.json` | `cko-eng-p6-001` | English | P6 Primary | Reading Comprehension |
| `science_p5_photosynthesis.json` | `cko-sci-p5-001` | Science | P5 Primary | Photosynthesis |
| `social_studies_p6_uganda_geography.json` | `cko-sst-p6-001` | Social Studies | P6 Primary | Physical Geography of Uganda |
| `ict_s1_introduction_to_computers.json` | `cko-ict-s1-001` | ICT | S1 Lower Secondary | Introduction to Computers |

Each fixture contains:
- Full `curriculum`, `subject`, `topic` with `learning_outcomes`
- At least 1 `Competency`
- 2 `KnowledgeContent` blocks (one concept/definition, one worked example or summary)
- 3 `AssessmentItem` objects (mix of MCQ, True/False, and short answer)
- All `learning_outcome_codes` in assessment items verified against topic outcomes

---

## 9. Running the tests

```sh
cd apps/intelligence

# Run only knowledge layer tests
pytest tests/knowledge/ -v

# Run with coverage report
pytest tests/knowledge/ --cov=app/knowledge --cov-report=term-missing

# Run a single test file
pytest tests/knowledge/test_serialisation.py -v

# Run parametrised fixture tests only
pytest tests/knowledge/test_serialisation.py::TestSampleFixtures -v
```

### Test coverage summary

| Module | Coverage |
|---|---|
| `schemas/enums.py` | 100% |
| `schemas/metadata.py` | 98% |
| `schemas/curriculum.py` | 100% |
| `schemas/content.py` | 100% |
| `schemas/cko.py` | 100% |
| `validators/registry.py` | 100% |
| `validators/rules.py` | 86% |
| `objects/factory.py` | 92% |

### Test categories at a glance

| File | What it tests |
|---|---|
| `test_schemas.py` | Every Pydantic model: valid construction, field constraints, enum values, immutability |
| `test_cko.py` | Root CKO: cross-field validators, convenience properties, lifecycle status |
| `test_validators.py` | Standalone rule functions, CKOValidator collect-all behaviour |
| `test_serialisation.py` | `model_dump`, `model_dump_json`, round-trip, all 5 fixtures, CKORepository queries, CKOBuilder |
| `test_versioning.py` | `CurriculumVersion` model rules, `CurriculumVersionRegistry` resolution and backward compatibility |

---

## 10. Curriculum versioning

`app/knowledge/schemas/versioning.py` and `app/knowledge/versioning/` add
support for dated, authority-issued curriculum releases — **NCDC** syllabi
and schemes of work, and **UNEB** assessment standards — without changing
how any existing CKO is authored, stored, or validated.

### Why a separate model from `Curriculum`

`Curriculum` (in `curriculum.py`) is the framework itself — e.g. *"Uganda
Primary School Curriculum"*. `CurriculumVersion` is one dated, versioned
*release* of that framework. A single `Curriculum.code` can have many
`CurriculumVersion` records over time as NCDC revises a syllabus, or as
UNEB issues a new assessment-standard version aligned to it:

```
Curriculum "UG-PRI-2018"  (the framework — unchanged, never versioned itself)
  │
  ├── CurriculumVersion "UG-PRI-2018-r1"   NCDC · v1.0.0 · 2018-02-01 → 2020-12-31 (superseded)
  ├── CurriculumVersion "UG-PRI-2018-r2"   NCDC · v2.0.0 · 2021-01-01 →            (active)
  └── CurriculumVersion "UG-UNEB-PLE-2023" UNEB · v1.0.0 · 2023-01-01 →            (active)
```

### Backward compatibility

`CKOMetadata.curriculum_version_id` is an **optional** field (default
`None`). This means:

- All five bundled sample fixtures — none of which set it — continue to
  validate exactly as before. Nothing was changed about them.
- `CKOValidator` gained one new rule, `validate_curriculum_version_id_shape`,
  which only checks the field's *shape* (non-blank) when it is set. It
  never requires the field, so no previously-valid CKO becomes invalid.
- `CurriculumVersionRegistry.get()` / `history_of()` resolve a version
  regardless of its `status` — a CKO referencing a since-superseded or
  archived version still resolves correctly; it does not become
  "not found" just because a newer release exists.

### Quick-start

```python
from datetime import date
from pathlib import Path

from app.knowledge.schemas.versioning import CurriculumAuthority
from app.knowledge.versioning import CurriculumVersionRegistry

registry = CurriculumVersionRegistry.from_directory(
    Path("app/knowledge/versioning/samples")
)

# Which NCDC syllabus version applied in 2019?
registry.resolve_effective(
    "UG-PRI-2018", as_of=date(2019, 1, 1), authority=CurriculumAuthority.NCDC
).version_id
# "UG-PRI-2018-r1"

# Which NCDC syllabus version is active today?
registry.resolve_effective("UG-PRI-2018", authority=CurriculumAuthority.NCDC).version_id
# "UG-PRI-2018-r2"

# Full history behind the current version, newest first:
[v.version_id for v in registry.history_of("UG-PRI-2018-r2")]
# ["UG-PRI-2018-r2", "UG-PRI-2018-r1"]
```

Referencing a version from a CKO (new CKOs only — existing ones are
unaffected):

```python
cko.metadata.curriculum_version_id = "UG-PRI-2018-r2"
```

> **Note on `resolve_effective` and authority:** a single `curriculum_code`
> can have versions from *both* NCDC and UNEB (see the diagram above). Pass
> `authority=` to disambiguate; omitting it searches across all authorities
> registered for that code, which is only unambiguous when you already know
> just one authority publishes versions there.
