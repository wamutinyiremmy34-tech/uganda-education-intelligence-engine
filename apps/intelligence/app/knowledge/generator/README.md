# CKO Generator — Intermediate Document → Canonical Knowledge Object

> Deterministic conversion of pipeline output into validated Canonical Knowledge Objects.
> No LLM calls. No embeddings. No vector store access.

---

## Table of Contents

1. [What this layer does](#1-what-this-layer-does)
2. [How curriculum documents become CKOs](#2-how-curriculum-documents-become-ckos)
3. [Mapping strategy](#3-mapping-strategy)
4. [Validation workflow](#4-validation-workflow)
5. [Traceability](#5-traceability)
6. [Package layout](#6-package-layout)
7. [Quick-start examples](#7-quick-start-examples)
8. [Known limitations](#8-known-limitations)
9. [Running the tests](#9-running-the-tests)

---

## 1. What this layer does

The generator sits between the document pipeline (`app/pipeline`) and the
knowledge schema (`app/knowledge/schemas`):

```
IntermediateDocument                    (app.pipeline)
        │
        ▼
CKOGenerator.generate(document)         (this package)
        │
        ├── split_into_topic_blocks()   → one TopicBlock per detected topic
        │
        └── per topic block:
                mapper   → derive Curriculum / Subject / Topic / Competencies /
                           KnowledgeContent / AssessmentItem / CKOMetadata
                validator → construct + validate CanonicalKnowledgeObject
        │
        ▼
DocumentGenerationResult
        ├── ckos              list[CanonicalKnowledgeObject]   (only the valid ones)
        ├── outcomes          per-topic success/failure detail
        └── document_errors   fatal, document-level rejection reasons
```

A single document may produce **zero, one, or many** CKOs. Zero happens when
the document lacks the curriculum metadata or content needed to build even
one valid object — the generator reports *why* rather than guessing.

---

## 2. How curriculum documents become CKOs

1. **Topic splitting** — `split_into_topic_blocks()` groups the document's
   already-classified `IntermediateSection`s at `SectionType.TOPIC` /
   `SUB_TOPIC` boundaries. A document with no topic heading at all is
   treated as one implicit topic covering the whole document.
2. **Field mapping** — `CKOFieldMapper` turns each `TopicBlock` into the
   pieces a `CanonicalKnowledgeObject` needs (see §3).
3. **Assembly + validation** — `GenerationValidator` constructs the Pydantic
   model from those pieces and runs the existing `CKOValidator` registry
   rules. Either layer failing rejects that topic's CKO with a full list of
   reasons; other topics in the same document are unaffected.

---

## 3. Mapping strategy

| CKO field | Derived from | Notes |
|---|---|---|
| `subject.subject_area` | `document.subject` (`SubjectHint`) | Direct 1:1 enum value conversion. |
| `subject.education_level` | `document.education_level` + `document.class_level` | `grade_or_year` uses the class level (`"P5"`, `"S1"`) when known, else the education level label. |
| `topic.name` / description | `TOPIC`/`SUB_TOPIC` heading text + body | Falls back to `document.detected_title` / `document.title` when no topic heading exists. |
| `learning_outcomes` | `LEARNING_OUTCOMES` section bodies | Bulleted/numbered lines are split; generic preamble sentences ("By the end of this topic...") are skipped. Bloom's level is inferred per outcome from its verb (`identify`→remember, `explain`→understand, `apply`→apply, …). |
| `knowledge_content` | `EXAMPLES`, `ACTIVITIES`, `EXERCISES`, `SUMMARY`, `INTRODUCTION`, `CONTENT`, … sections | Each non-empty section becomes one `KnowledgeContent` block; `SectionType → ContentType` mapping is a fixed table in `mapper.py`. `REFERENCES` sections are intentionally excluded (bibliographic, not teaching content). |
| `assessment_items` | `ASSESSMENT` section bodies | Parsed with a deterministic Q/A grammar — see §3.1. Questions without a resolvable answer **and** explanation are skipped, not guessed. |
| `overall_difficulty` | Highest Bloom's level among the topic's learning outcomes | Defaults to `UNDERSTAND` when no outcomes are found. |
| `metadata.*` | Document + topic block | See §5, Traceability. |

Two fields are **not** derivable from document content and are filled from
fixed, disclosed platform reference data instead of being invented per document:

- **`curriculum`** (code/name/authority/year) — the pipeline has no way to
  detect *which* official NCDC curriculum a document belongs to. A small
  registry in `mapper.py` (`_CURRICULUM_REGISTRY`) supplies the standard
  Ugandan curriculum descriptor for each education level. This is the same
  constant for every document at that level — not a per-document guess.
- **`competencies`** — the schema requires at least one `Competency`, but no
  `SectionType` corresponds to "competencies." `derive_competencies()`
  mechanically restates the topic's own (verbatim, document-derived)
  learning outcomes as a single templated competency statement.

Everything else the task lists — Subject, Education Level, Class, Topic,
Learning Outcomes, Examples, Activities, Assessment, Metadata — comes only
from content already present on the `IntermediateDocument`.

### 3.1 Assessment Q/A grammar

```
Q1. What is a fraction?
A) A whole number
B) A part of a whole
C) A type of shape
Answer: B
Explanation: A fraction represents a part of a whole.
```

```
Q: Define numerator.
Answer: The top number in a fraction.
Explanation: The numerator shows how many parts are being counted.
```

- ≥ 2 lettered options → `MULTIPLE_CHOICE` (the answer may be a letter or
  the option's exact text).
- No options, answer is `True`/`False` → `TRUE_FALSE`.
- No options, free text → `SHORT_ANSWER` (`LONG_ANSWER` past 25 words).
- Missing `Answer:` or `Explanation:` → the block is skipped with a warning;
  no `AssessmentItem` is created for it.

---

## 4. Validation workflow

```python
GenerationValidator.build_and_validate(**kwargs) -> ValidationOutcome
```

1. **Pydantic construction** — `CanonicalKnowledgeObject(**kwargs)`. Any
   `ValidationError` (missing required field, failed pattern, a nested
   model's own validator, …) is caught and reformatted as
   `"<field.path>: <message>"` strings.
2. **`CKOValidator.validate()`** — the existing registry of 11 cross-object
   rules (unique codes, assessment items referencing real learning outcome
   codes, non-blank content, …), unchanged from `app/knowledge/validators`.

`ValidationOutcome.cko` is `None` whenever *either* layer reports a problem;
`ValidationOutcome.errors` always contains the complete list, never just the
first failure.

`CKOGenerator` never raises. A topic that fails validation becomes a
`CKOGenerationOutcome` with `cko=None` and populated `errors`; it does not
stop the rest of the document from generating.

---

## 5. Traceability

Every generated CKO carries these fields, mapped as follows:

| Requirement | Where it lives |
|---|---|
| Source document | `metadata.source` — `document.source.source_path` |
| Page reference (when available) | `metadata.source_page` — a line-range locator (e.g. `"lines 12-47"`); the pipeline collapses page boundaries during cleaning, so this is the finest-grained locator actually available |
| Document title | `metadata.extra["document_title"]` — `document.title` |
| Generator version | `metadata.created_by` (`"cko-generator/<version>"`) and `metadata.extra["generator_version"]` |
| Timestamp | `metadata.created_at` / `metadata.updated_at` (auto-populated at construction) |

`metadata.extra["pipeline_version"]` and `metadata.extra["topic_block_index"]`
are also recorded to make it possible to trace a CKO back to the exact
pipeline run and topic block that produced it.

---

## 6. Package layout

```
app/knowledge/
├── generator/
│   ├── generator.py     CKOGenerator, CKOGenerationOutcome, DocumentGenerationResult
│   ├── mapper.py        CKOFieldMapper, TopicBlock, split_into_topic_blocks(),
│   │                    infer_bloom_level(), extract_assessment_items()
│   └── validator.py     GenerationValidator, ValidationOutcome
│
└── services/
    └── knowledge_service.py   KnowledgeService — file path → CKOs, end to end
```

`CKOGenerator` depends only on `CKOFieldMapper` and `GenerationValidator`
(both injected, both replaceable). `KnowledgeService` depends only on
`PipelineService` and `CKOGenerator` (also injected) — it is the single
place that imports both `app.pipeline` and `app.knowledge`, so neither
package depends on the other.

---

## 7. Quick-start examples

### Generate from an already-built `IntermediateDocument`

```python
from app.knowledge.generator import CKOGenerator

result = CKOGenerator().generate(document)

if result.is_successful:
    for cko in result.ckos:
        print(cko.display_title)
else:
    print("Document-level errors:", result.document_errors)
    for outcome in result.outcomes:
        if not outcome.is_successful:
            print(outcome.topic_title, "→", outcome.errors)
```

### Generate directly from a file on disk

```python
from app.knowledge.services import KnowledgeService

service = KnowledgeService()
result = service.generate_from_file("ncdc_p5_mathematics.txt")
print(len(result.ckos), "CKO(s) generated")
```

---

## 8. Known limitations

| Limitation | Why |
|---|---|
| Multi-line questions in the assessment grammar are not supported | The question is read from the first line of each `Q...` block only. |
| `metadata.curriculum_code` is left unset | An official NCDC code cannot be derived without a real curriculum-code registry; leaving it `None` is more honest than inventing one. |
| `metadata.source_page` is a line range, not a page number | `IntermediateDocument.cleaned_text` is a single concatenated string; per-page boundaries are not preserved past the cleaning stage. |
| One `Competency` per topic | The pipeline has no "competencies" section to extract from; see §3. |

---

## 9. Running the tests

```sh
cd apps/intelligence

pytest tests/knowledge/test_generator.py tests/knowledge/test_knowledge_service.py -v

pytest tests/knowledge/test_generator.py --cov=app/knowledge/generator --cov-report=term-missing
```
