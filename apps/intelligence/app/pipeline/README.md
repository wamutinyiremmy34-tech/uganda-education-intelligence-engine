# Curriculum Intelligence Pipeline

> Transforms raw educational documents (PDF, DOCX, TXT) into structured
> `IntermediateDocument` objects ready for Canonical Knowledge Object (CKO) generation.

---

## Table of Contents

1. [Architecture overview](#1-architecture-overview)
2. [Processing stages](#2-processing-stages)
3. [Supported input formats](#3-supported-input-formats)
4. [Package layout](#4-package-layout)
5. [Quick-start examples](#5-quick-start-examples)
6. [Stage reference](#6-stage-reference)
7. [Running the tests](#7-running-the-tests)
8. [Future integration with Knowledge Objects](#8-future-integration-with-knowledge-objects)

---

## 1. Architecture overview

```
Document on disk  (PDF / DOCX / TXT)
        │
        ▼  Stage 1 ── Extraction
  ┌─────────────┐
  │ BaseExtractor│  format-specific subclass
  │  PDFExtractor│  pypdf — page-by-page text
  │ DOCXExtractor│  python-docx — heading markers + tables
  │ TextExtractor│  chardet encoding detection
  └──────┬──────┘
         │  ExtractionResult { RawDocument, status, warnings }
         ▼  Stage 2 ── Cleaning
  ┌─────────────┐
  │ TextCleaner │  11-stage normalisation: CRLF, OCR fixes,
  │             │  page numbers, NCDC headers, blank lines…
  └──────┬──────┘
         │  cleaned_text  (single string)
         ▼  Stage 3 ── Detection
  ┌──────────────────┐
  │  HeadingDetector │  5 strategies: DOCX markers, Markdown ATX,
  │                  │  Setext, ALL-CAPS, title-case isolated lines
  ├──────────────────┤
  │  SectionDetector │  segments text into typed blocks
  ├──────────────────┤
  │  CurriculumSec-  │  40+ keyword patterns → SectionType enum
  │  tionClassifier  │
  └──────┬───────────┘
         │  list[DetectedHeading] + list[DetectedSection]
         ▼  Stage 4 ── Transform
  ┌──────────────────────────┐
  │ IntermediateDocumentBuilder│  assembles all stage outputs
  └──────────────┬───────────┘
                 │
                 ▼
        IntermediateDocument
        (structured, validated, serialisable)
```

### Key design decisions

| Concern | Approach |
|---|---|
| Never-raise contract | `BaseExtractor.extract()` and `PipelineService._run()` catch all exceptions and reflect failures in result objects |
| Dependency injection | `PipelineService` accepts all collaborators at construction — test stages independently by injecting stubs |
| Single Responsibility | One class per concern: extract, clean, detect-headings, detect-sections, classify, transform |
| Open/Closed | New formats → new `BaseExtractor` subclass. New section keywords → new entry in `_KEYWORD_MAP`. No existing code changes required. |
| Pydantic v2 frozen models | All data models are immutable after construction, preventing accidental mutation between stages |

---

## 2. Processing stages

### Stage 1 — Extraction

Reads the source file and produces one `ExtractedPage` per logical page (or one for the whole file if the format has no page concept).

| Extractor | Library | Page concept | Notes |
|---|---|---|---|
| `PDFExtractor` | `pypdf` | Yes — 1-based | Image-only pages flagged `has_content=False` |
| `DOCXExtractor` | `python-docx` | No — single page | Heading styles emitted as `[H1]`…`[H4]` prefix markers |
| `TextExtractor` | `chardet` | No — single page | Auto-detects encoding; falls back to `latin-1` |

Every extractor returns an `ExtractionResult` with one of three statuses:

| Status | Meaning |
|---|---|
| `SUCCESS` | All pages extracted cleanly |
| `PARTIAL` | Some pages blank (image-only PDF) or file was empty |
| `FAILED` | File not found, corrupt, or unreadable — `document` is `None` |

### Stage 2 — Cleaning

`TextCleaner` applies 11 normalisation stages **in order**, recording which stages changed the text in `CleaningResult.changes`:

| # | Stage | What it fixes |
|---|---|---|
| 1 | Normalise line endings | `\r\n` / `\r` → `\n` |
| 2 | Replace form-feeds | `\x0c` page separators → `\n\n` |
| 3 | Expand tabs | `\t` → single space |
| 4 | Remove control characters | Null bytes, bell, BS, etc. |
| 5 | OCR artefact fixes | `ﬁ/ﬂ/ﬀ` ligatures, smart quotes, em-dashes, bullets, NBSP, soft hyphens |
| 6 | Strip trailing whitespace | Per-line trailing spaces removed |
| 7 | Remove page-number lines | Standalone integers, `Page N of M` |
| 8 | Remove header/footer lines | Uganda NCDC headers, Ministry headers, `© …`, `All rights reserved` |
| 9 | Collapse blank lines | 3+ consecutive blank lines → 2 |
| 10 | Normalise inter-word spaces | 2+ spaces within a line → 1 |
| 11 | Strip document edges | Leading/trailing blank lines from whole document |

### Stage 3 — Detection

**HeadingDetector** runs 5 strategies in priority order (earlier strategies take precedence, preventing double-detection):

1. **DOCX style markers** — `[H1]`…`[H4]` prefixes emitted by `DOCXExtractor`
2. **Markdown ATX** — lines beginning with `#`…`####`
3. **Setext underlines** — lines followed by `===` (H1) or `---` (H2)
4. **ALL-CAPS lines** — uppercase lines 4–80 chars (common in NCDC PDFs)
5. **Title-case isolated** — short (≤ 60 char) title-case lines surrounded by blank lines

**CurriculumSectionClassifier** maps each heading to a `SectionType` using 40+ regex patterns aligned to Ugandan NCDC document conventions:

| Pattern examples | SectionType |
|---|---|
| `learning outcome`, `by the end of` | `LEARNING_OUTCOMES` |
| `^topic`, `^unit \d`, `^chapter \d` | `TOPIC` |
| `objective`, `aim`, `purpose` | `OBJECTIVES` |
| `activit`, `task`, `practice` | `ACTIVITIES` |
| `exercise`, `drill`, `worksheet` | `EXERCISES` |
| `example`, `illustration` | `EXAMPLES` |
| `assessment`, `quiz`, `exam` | `ASSESSMENT` |
| `summary`, `key point`, `recap` | `SUMMARY` |
| `reference`, `bibliography` | `REFERENCES` |
| `introduction`, `overview` | `INTRODUCTION` |

**SectionDetector** segments the cleaned text using heading line numbers as boundaries. Text before the first heading becomes a preamble `CONTENT` section.

### Stage 4 — Transform

`IntermediateDocumentBuilder` assembles all stage outputs into an `IntermediateDocument`:

```
IntermediateDocument
├── title                  str
├── source                 DocumentSourceMetadata
│   ├── source_path        str
│   ├── format             DocumentFormat
│   ├── extraction_status  ExtractionStatus
│   ├── total_pages        int
│   ├── encoding           str | None
│   ├── original_title     str | None
│   ├── original_author    str | None
│   ├── extraction_warnings list[str]
│   └── processed_at       datetime (UTC)
├── headings               list[IntermediateHeading]
│   └── { text, level, line_number, detection_method }
├── sections               list[IntermediateSection]
│   └── { heading, section_type, body, start_line, end_line, word_count }
├── cleaned_text           str
└── pipeline_version       str
```

---

## 3. Supported input formats

| Format | Extension | Library | Encoding detection |
|---|---|---|---|
| PDF | `.pdf` | pypdf 5.1.0 | N/A (binary) |
| DOCX | `.docx` | python-docx 1.1.2 | N/A (XML inside ZIP) |
| Plain text | `.txt` | chardet 5.2.0 | Auto-detect; fallback latin-1 |

**Image-only PDFs** (scanned documents) are returned with `PARTIAL` status and `has_content=False` pages. OCR support is a future milestone.

---

## 4. Package layout

```
app/pipeline/
│
├── models.py              Domain models + enums shared across all stages
│
├── extractors/
│   ├── base.py            BaseExtractor ABC — never-raise contract
│   ├── pdf.py             PDFExtractor
│   ├── docx.py            DOCXExtractor
│   ├── text.py            TextExtractor
│   └── __init__.py        get_extractor(), extractor_for_path()
│
├── cleaners/
│   └── text_cleaner.py    TextCleaner + CleaningResult
│
├── detectors/
│   ├── headings.py        HeadingDetector + DetectedHeading
│   ├── sections.py        SectionDetector + DetectedSection
│   └── curriculum.py      CurriculumSectionClassifier
│
├── transformers/
│   └── intermediate.py    IntermediateDocument + IntermediateDocumentBuilder
│
├── services/
│   └── pipeline_service.py  PipelineService + PipelineResult
│
└── __init__.py            Top-level convenience re-exports
```

---

## 5. Quick-start examples

### Process a single file

```python
from pathlib import Path
from app.pipeline import PipelineService, SectionType

service = PipelineService()
result = service.process_file(Path("ncdc_p5_mathematics.pdf"))

if result.is_successful:
    doc = result.document
    print(doc.title)           # "NCDC P5 Mathematics"
    print(doc.word_count)      # 4821
    print(doc.heading_count)   # 14
    print(doc.section_count)   # 17

    # Access sections by type
    outcomes = doc.get_sections(SectionType.LEARNING_OUTCOMES)
    for s in outcomes:
        print(s.heading, "→", s.word_count, "words")

else:
    print("Pipeline failed:", result.errors)
```

### Use a specific extractor directly

```python
from app.pipeline.extractors import PDFExtractor

extractor = PDFExtractor()
extraction = extractor.extract("syllabus.pdf")

print(extraction.status)           # ExtractionStatus.SUCCESS
print(extraction.document.title)   # from PDF metadata or filename
for page in extraction.document.pages:
    print(f"Page {page.page_number}: {page.char_count} chars")
```

### Clean text independently

```python
from app.pipeline.cleaners.text_cleaner import TextCleaner

cleaner = TextCleaner()
result = cleaner.clean(raw_text)

print(result.cleaned_text)
print("Changes applied:", result.changes)
print(f"Reduced from {result.original_length} → {result.cleaned_length} chars")
```

### Detect headings and sections

```python
from app.pipeline.detectors.headings import HeadingDetector
from app.pipeline.detectors.sections import SectionDetector

headings = HeadingDetector().detect(cleaned_text)
sections = SectionDetector().detect(cleaned_text, headings)

for section in sections:
    print(f"[{section.section_type}] {section.heading_text} — {section.word_count} words")
```

### Inject a custom extractor (testing / DI)

```python
from app.pipeline.services.pipeline_service import PipelineService
from app.pipeline.extractors.base import BaseExtractor

class MockExtractor(BaseExtractor):
    ...

service = PipelineService()
result = service.process_file_with_extractor(path, MockExtractor())
```

### Serialise an IntermediateDocument to JSON

```python
import json

json_str = doc.model_dump_json(indent=2)
restored = IntermediateDocument.model_validate_json(json_str)
assert restored.title == doc.title
```

---

## 6. Stage reference

### `PipelineService`

```python
PipelineService(
    cleaner: TextCleaner | None = None,
    heading_detector: HeadingDetector | None = None,
    section_detector: SectionDetector | None = None,
    pipeline_version: str = "1.0.0",
)
```

| Method | Returns | Notes |
|---|---|---|
| `process_file(path)` | `PipelineResult` | Infers extractor from file extension |
| `process_file_with_extractor(path, extractor)` | `PipelineResult` | Uses supplied extractor |

### `PipelineResult`

| Field | Type | Description |
|---|---|---|
| `document` | `IntermediateDocument \| None` | `None` on failure |
| `errors` | `list[str]` | Fatal stage errors |
| `warnings` | `list[str]` | Non-fatal extraction / cleaning notes |
| `source_path` | `str` | Resolved path of the source file |
| `is_successful` | `bool` (property) | `True` when `document` is not `None` and `errors` is empty |

### `DocumentFormat` enum

`pdf` · `docx` · `txt` · `unknown`

### `SectionType` enum

`topic` · `sub_topic` · `learning_outcomes` · `objectives` · `activities` ·
`examples` · `exercises` · `assessment` · `summary` · `references` ·
`introduction` · `content` · `unknown`

### `HeadingLevel` enum

`h1` · `h2` · `h3` · `h4` · `body`

---

## 7. Running the tests

```sh
cd apps/intelligence

# All pipeline tests
pytest tests/pipeline/ -v

# With coverage for pipeline modules only
pytest tests/pipeline/ --cov=app/pipeline --cov-report=term-missing

# Single test file
pytest tests/pipeline/test_cleaner.py -v
```

### Test coverage summary

| Module | Coverage |
|---|---|
| `models.py` | 100% |
| `cleaners/text_cleaner.py` | 100% |
| `detectors/curriculum.py` | 100% |
| `detectors/headings.py` | 100% |
| `detectors/sections.py` | 100% |
| `transformers/intermediate.py` | 100% |
| `extractors/base.py` | 96% |
| `extractors/text.py` | 87% |
| `extractors/docx.py` | 82% |
| `extractors/pdf.py` | 73% |
| `services/pipeline_service.py` | 89% |

### Test files

| File | Tests | What is tested |
|---|---|---|
| `test_models.py` | 22 | Enum values, `ExtractedPage` auto-char-count, `RawDocument` properties, `ExtractionResult.is_successful` |
| `test_extractors.py` | 35 | TXT (UTF-8, latin-1, empty, missing), PDF (valid, corrupt, missing), DOCX (valid, headings, metadata, corrupt), registry helpers |
| `test_cleaner.py` | 35 | Each cleaning stage individually + combined pipeline, `CleaningResult` properties |
| `test_detectors.py` | 45 | All 5 heading strategies, 22 classifier patterns, section segmentation, ordering |
| `test_intermediate.py` | 26 | `IntermediateSection` word-count, `DocumentSourceMetadata`, builder fluent API, document properties |
| `test_pipeline_service.py` | 35 | DI injection, stub extractor, never-raise contract, full TXT/DOCX/PDF pipeline runs |

---

## 8. Future integration with Knowledge Objects

The `IntermediateDocument` is the designed handoff point to the CKO generation layer. The planned integration path is:

```
IntermediateDocument
        │
        ▼  CKOGenerator  (future milestone)
        │
        ├── reads  sections[type=LEARNING_OUTCOMES]  →  LearningOutcome[]
        ├── reads  sections[type=TOPIC / SUB_TOPIC]  →  Topic, Subject
        ├── reads  sections[type=CONTENT / EXAMPLES] →  KnowledgeContent[]
        ├── reads  sections[type=ASSESSMENT]          →  AssessmentItem[]
        ├── reads  sections[type=SUMMARY]             →  KnowledgeContent (summary type)
        └── wraps everything in                       →  CanonicalKnowledgeObject
```

Each `IntermediateSection.body` will be passed to the LLM engine (via the
`AIOrchestrator`) for structured extraction. The `CKOMetadata.source` and
`source_page` fields will be populated from `DocumentSourceMetadata.source_path`
and the section's `start_line` / `end_line` range.

### What still needs to be built

| Milestone | Description |
|---|---|
| OCR support | Integrate `pytesseract` or `azure-cognitiveservices-vision-computervision` for scanned PDFs |
| CKO Generator | LLM-assisted extraction of `LearningOutcome`, `Competency`, and `AssessmentItem` objects from `IntermediateSection` bodies |
| RAG chunking | Chunk `IntermediateDocument.cleaned_text` at section boundaries for embedding |
| Batch processing | `PipelineService.process_directory()` with parallel workers and progress tracking |
| Metadata enrichment | Detect `EducationLevel` and `SubjectArea` from document title / content automatically |
