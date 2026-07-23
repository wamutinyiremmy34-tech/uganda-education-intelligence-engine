# Knowledge Repository

> Storage and retrieval for Canonical Knowledge Objects.
> No embeddings. No vector database. No LLM calls.

---

## Table of Contents

1. [Architecture](#1-architecture)
2. [Relationship to the existing `CKORepository`](#2-relationship-to-the-existing-ckorepository)
3. [Interface](#3-interface)
4. [Repository implementations](#4-repository-implementations)
5. [Validation, duplicates, and timestamps](#5-validation-duplicates-and-timestamps)
6. [Search](#6-search)
7. [Import / export](#7-import--export)
8. [Package layout](#8-package-layout)
9. [Quick-start examples](#9-quick-start-examples)
10. [Future vector integration](#10-future-vector-integration)
11. [Running the tests](#11-running-the-tests)

---

## 1. Architecture

```
KnowledgeRepository (ABC)                    interfaces/
   │
   ├── save() / get_by_id() / update() / delete()    ← abstract, backend-specific
   ├── list() / exists() / count()                     ← abstract, backend-specific
   │
   └── search() / find_by_subject() / find_by_class()  ← concrete — Template
       find_by_topic() / find_by_curriculum_version()     Method built on list()
              │
              ▼
       filter_ckos(list(), SearchFilter)               models/
              (one shared, deterministic implementation
               every backend gets for free)

Concrete backends                            memory/  ·  filesystem/
   InMemoryKnowledgeRepository   — dict[str, CKORecord]
   FilesystemKnowledgeRepository — one {cko_id}.json (a CKORecord dump) per file

KnowledgeRepositoryService                   services/
   import_from_directory() / export_to_directory()
   — works with *either* backend via injection; reads/writes bare CKO JSON

Exceptions                                   exceptions/
   KnowledgeRepositoryError
     ├── DuplicateCKOError     (save() on an existing id)
     ├── CKONotFoundError      (update() on an unknown id)
     ├── CKOValidationError    (CKOValidator rejected the CKO)
     └── RepositoryIOError     (filesystem read/write/parse failure)
```

Only `save`, `get_by_id`, `update`, `delete`, `list`, `exists`, and `count`
are backend-specific. `search()` and every `find_by_*` method are defined
**once**, on the abstract base class itself, in terms of `list()` — so the
in-memory and filesystem backends can never disagree about what "matches a
filter" means. Adding a third backend later (e.g. a SQL-backed one) only
requires implementing those seven primitives.

---

## 2. Relationship to the existing `CKORepository`

`app.knowledge.objects.factory.CKORepository` (built in an earlier
milestone) still exists, unchanged, and is still what the CKO Generator's
own examples use for simple "load a directory of sample fixtures into
memory" scenarios.

This package is a **separate, more complete facility** for anywhere CKOs
need real repository semantics — duplicate rejection, update-vs-create
distinction, storage timestamps, structured search, pluggable backends —
rather than a load-once, read-only cache:

| | `CKORepository` | `KnowledgeRepository` (this package) |
|---|---|---|
| Mutation | None — load-only | `save` / `update` / `delete` |
| Duplicate handling | Last file loaded wins silently | `DuplicateCKOError` |
| Update vs. create | Not distinguished | Distinguished (`CKONotFoundError` on bad `update()`) |
| Timestamps | None beyond the CKO's own `metadata.created_at` | Repository-level `stored_at` / `updated_at` / `storage_version` |
| Backends | In-memory only | In-memory **and** filesystem, same interface |
| Search | `filter_by_subject_area`, `filter_by_education_level` | `search()` + 4 named `find_by_*`, one shared implementation |

Neither replaces the other today; `CKORepository` was left untouched.

---

## 3. Interface

```python
class KnowledgeRepository(ABC):
    def save(self, cko: CanonicalKnowledgeObject) -> CKORecord: ...
    def get_by_id(self, cko_id: str) -> CanonicalKnowledgeObject | None: ...
    def update(self, cko: CanonicalKnowledgeObject) -> CKORecord: ...
    def delete(self, cko_id: str) -> bool: ...
    def list(self) -> list[CanonicalKnowledgeObject]: ...
    def exists(self, cko_id: str) -> bool: ...
    def count(self) -> int: ...

    # concrete, shared by every backend:
    def search(self, filters: SearchFilter) -> list[CanonicalKnowledgeObject]: ...
    def find_by_subject(self, subject_area: SubjectArea) -> list[CanonicalKnowledgeObject]: ...
    def find_by_class(self, grade_or_year: str) -> list[CanonicalKnowledgeObject]: ...
    def find_by_topic(self, topic_code: str) -> list[CanonicalKnowledgeObject]: ...
    def find_by_curriculum_version(self, curriculum_version_id: str) -> list[CanonicalKnowledgeObject]: ...
```

---

## 4. Repository implementations

### `InMemoryKnowledgeRepository`

A `dict[str, CKORecord]`. No I/O, no persistence across process restarts —
ideal for tests and short-lived scopes.

### `FilesystemKnowledgeRepository`

One JSON file per CKO, named `{cko_id}.json`, inside a directory supplied
at construction (created automatically if missing). Each file's contents
are a **`CKORecord`** — the CKO plus repository bookkeeping — not a bare
CKO. Reading a corrupt or foreign-shaped file raises `RepositoryIOError`
rather than crashing the whole `list()`/`count()` call silently.

Both backends take the same injected validator (defaulting to the real
`CKOValidator`), constructed the same way:

```python
InMemoryKnowledgeRepository(validate_fn=CKOValidator.validate)          # default
FilesystemKnowledgeRepository(directory, validate_fn=CKOValidator.validate)  # default
```

Passing a stub `validate_fn` in tests exercises the duplicate/not-found/
timestamp logic without depending on every real validation rule.

---

## 5. Validation, duplicates, and timestamps

Every `save()`:
1. Rejects the call with `DuplicateCKOError` if `cko.cko_id` is already stored.
2. Runs the injected validator; raises `CKOValidationError` (carrying the
   full list of violations) if it returns any.
3. Stamps `stored_at` and `updated_at` to the same "now", `storage_version=1`.

Every `update()`:
1. Rejects the call with `CKONotFoundError` if `cko.cko_id` is **not**
   already stored (`update()` never creates — use `save()` for that).
2. Runs the same validator.
3. Preserves the original `stored_at`, refreshes `updated_at` to "now", and
   increments `storage_version`.

---

## 6. Search

`SearchFilter` is a plain Pydantic model — every set field must match
exactly; unset fields are ignored:

```python
from app.knowledge.repository import SearchFilter
from app.knowledge.schemas.enums import SubjectArea, EducationLevel

SearchFilter(
    subject_area=SubjectArea.MATHEMATICS,
    education_level=EducationLevel.PRIMARY,
    grade_or_year="P5",
    topic_code="T-003",
    curriculum_version_id="UG-PRI-2018-r2",
    document_source="Uganda Primary Mathematics Curriculum, Grade 5",
)
```

covers every field the task calls for — Subject, Education level, Class,
Topic, Curriculum version, Document source — via one general-purpose
`search()` call, plus the four named `find_by_*` convenience methods for
the most common single-field lookups. There is no fuzzy or semantic
matching anywhere here; every check is a plain equality comparison (see
§10 for where that eventually changes).

---

## 7. Import / export

`KnowledgeRepositoryService` reads and writes **bare CKO JSON** — the same
shape as `app/knowledge/objects/samples/*.json` — which is deliberately
*not* the same as `FilesystemKnowledgeRepository`'s own on-disk format
(`CKORecord`, with bookkeeping fields attached). This means:

- The existing sample fixtures can be imported directly, into either backend.
- Anything this service exports can be read back by the existing
  `CKORepository.from_directory()` loader too.
- Import never aborts partway through: a malformed or duplicate file is
  recorded in `ImportResult.skipped` and the rest of the directory is still
  processed.

```python
service = KnowledgeRepositoryService(repository=InMemoryKnowledgeRepository())
result = service.import_from_directory("app/knowledge/objects/samples")
result.imported_count   # 5
result.skipped           # []

service.export_to_directory("/tmp/cko-export")   # -> 5
```

---

## 8. Package layout

```
app/knowledge/repository/
├── interfaces/
│   └── repository.py         KnowledgeRepository (ABC)
├── models/
│   └── models.py               CKORecord, SearchFilter, filter_ckos
├── exceptions/
│   └── exceptions.py            KnowledgeRepositoryError and subclasses
├── memory/
│   └── repository.py             InMemoryKnowledgeRepository
├── filesystem/
│   └── repository.py              FilesystemKnowledgeRepository
└── services/
    └── repository_service.py      KnowledgeRepositoryService, ImportResult
```

---

## 9. Quick-start examples

```python
from pathlib import Path
from app.knowledge.repository import (
    InMemoryKnowledgeRepository, FilesystemKnowledgeRepository,
    KnowledgeRepositoryService, SearchFilter,
    DuplicateCKOError, CKONotFoundError,
)
from app.knowledge.schemas.enums import SubjectArea

repo = InMemoryKnowledgeRepository()
record = repo.save(cko)               # CKORecord
repo.exists(cko.cko_id)                # True
repo.count()                            # 1

try:
    repo.save(cko)                     # same id again
except DuplicateCKOError:
    ...

updated = cko.model_copy(update={...})
repo.update(updated)                    # storage_version -> 2

repo.find_by_subject(SubjectArea.MATHEMATICS)
repo.search(SearchFilter(grade_or_year="P5", topic_code="T-003"))

# Durable, JSON-file-backed variant — same interface:
fs_repo = FilesystemKnowledgeRepository(Path("data/ckos"))
KnowledgeRepositoryService(fs_repo).import_from_directory("app/knowledge/objects/samples")
```

---

## 10. Future vector integration

This milestone is explicitly deterministic: `SearchFilter.matches()` is a
handful of equality checks, nothing more. When embeddings/RAG land in a
later milestone, the intended integration point is additive, not a
rewrite:

- A new backend, e.g. `VectorKnowledgeRepository`, implements the same
  seven `KnowledgeRepository` primitives — callers that only know the
  interface don't change.
- Semantic search becomes a new method (e.g. `search_similar(query_text,
  top_k)`) alongside — not replacing — `search()`, since exact
  curriculum/topic/version filtering will still be needed to scope a
  semantic query (e.g. "similar to this text, but only within P5
  Mathematics").
- `CanonicalKnowledgeObject.to_retrieval_text()` (already defined on the
  CKO schema) is the designed hand-off point for whatever chunking/
  embedding pipeline gets built — this package does not need to change to
  support it.

---

## 11. Running the tests

```sh
cd apps/intelligence

pytest tests/knowledge/repository/ -v
pytest tests/knowledge/repository/ --cov=app/knowledge/repository --cov-report=term-missing
```
