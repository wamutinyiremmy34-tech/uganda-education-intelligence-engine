# Bulk JSON Import Engine

> Bulk-import already-generated Canonical Knowledge Object (CKO) JSON
> directly into the Knowledge Repository and ChromaDB — bypassing the
> document-extraction pipeline entirely.

---

## 1. Why this exists

`app.acquisition` + `app.pipeline` (see their own READMEs) turn raw
PDF/DOCX/TXT/Markdown *documents* into CKOs via extraction, cleaning,
curriculum detection, and generation. That pipeline has no concept of JSON
input at all — by design, since a JSON file that's already a valid CKO
doesn't need any of that.

This package is a **separate, parallel engine** for exactly that case:
thousands of already-structured CKO JSON files (single files, multiple
files, a folder, or a ZIP archive) that need to become retrievable
knowledge with no extraction step in between.

It supersedes, operationally, `app.knowledge.repository.services.
KnowledgeRepositoryService.import_from_directory()` — which already parsed
bare CKO JSON from a directory, but never embedded/indexed anything into
ChromaDB (an imported CKO was invisible to the AI tutor) and had no
content-based duplicate detection. `KnowledgeRepositoryService` is left
unchanged and still used for its own tested contract (e.g. `export_to_directory`,
dev fixture loading) — this package is the production import path.

---

## 2. Pipeline

```
Input (files / folder / ZIP)
  │
  ▼
sources.iter_*()          — normalise to a lazy stream of ImportSourceItem,
  │                          one item's bytes in memory at a time; ZIP path
  │                          also enforces zip-slip / size / entry-count guards
  ▼
validation.parse_and_validate_cko()   — JSON parse + CKO schema validation
  │                                      (invalid -> recorded, run continues)
  ▼
duplicate_index.DuplicateIndex.check()  — cko_id exists? in-batch content
  │                                        hash seen? (deep-scan: also
  │                                        whole-repository content hash?)
  │                                        (duplicate -> recorded, skipped)
  ▼
repository.save()          — batched, per-item DuplicateCKOError/
  │                           CKOValidationError caught (-> database_failed)
  ▼
retrieval_service.index_many_tolerant()  — one batched embed_documents()
  │                                         call, per-item indexing isolation
  ▼
ImportReport               — total/imported/duplicates/invalid/
                              embedding_failures/indexing_failures/
                              database_failures/duration/success
```

At most one batch's worth of parsed CKOs (`Settings.IMPORT_EMBEDDING_BATCH_SIZE`,
default 100) is ever resident in memory — the whole run is a single pass
over a generator, never materialised into a list.

---

## 3. Duplicate detection

Three layers, cheapest first (see `duplicate_index.DuplicateIndex`):

1. **`cko_id` collision** — `repository.exists(cko_id)`, O(1), always checked.
2. **In-batch content-hash collision** — SHA-256 of `cko.to_retrieval_text()`
   (reusing `app.acquisition.validation.cko_duplicates.compute_content_checksum`),
   tracked in memory as files stream through, always checked.
3. **Whole-repository content-hash collision** (catches a content-identical
   CKO authored under an unrelated `cko_id`) — **opt-in only**
   (`deep_duplicate_scan=True` / `--deep-scan`), since it requires reading
   and hashing every already-stored CKO up front — real cost at "tens of
   thousands of existing CKOs" scale, not paid by default.

Deliberately does **not** reuse `ContentSimilarityDuplicateDetector`'s
`difflib`-based fuzzy near-duplicate matching (used by the acquisition
pipeline for the handful of CKOs generated from one document) — that's an
O(n²) cost across a batch, inappropriate for bulk-importing thousands of
files.

---

## 4. Security (ZIP handling)

`sources.iter_zip()` never calls `ZipFile.extractall()` — every entry is
read directly into memory one at a time, nothing is ever written to disk.

- **Zip-slip / path traversal**: every entry's *raw* path (before any
  sanitisation) is checked for `..` components, absolute paths, and
  Windows drive letters, and rejected (as a per-entry `SkippedSourceItem`,
  not a whole-run failure) if it would resolve outside a nominal
  extraction root.
- **Per-entry size cap** (`Settings.MAX_IMPORT_FILE_UNCOMPRESSED_BYTES`) —
  checked against the ZIP central directory's declared size, before any
  decompression.
- **Total uncompressed size cap** (`Settings.MAX_IMPORT_ZIP_UNCOMPRESSED_BYTES`)
  and **entry count cap** (`Settings.MAX_IMPORT_ZIP_ENTRY_COUNT`) — these
  abort the whole run (`ImportSizeLimitExceededError` → HTTP 413), since
  they're resource-exhaustion guards, not per-file problems.
- **Compression-ratio guard** — rejects an entry whose declared
  uncompressed size is more than 100× its compressed size, as
  defense-in-depth against a crafted zip bomb even under the per-file cap.

---

## 5. Entry points

### API — `POST /api/v1/knowledge/import-json`

`super_administrator`-only, synchronous, capped at
`Settings.MAX_IMPORT_FILES_PER_REQUEST` (default 500) files per request for
the multi-file-upload case (a single `.zip` upload is instead bounded by
its own size/entry-count limits above). Intended for small/medium ad-hoc
imports, e.g. from a future Super Admin portal. See
`app/api/v1/knowledge/routes.py`.

### CLI — `scripts/import_json_knowledge.py`

```sh
python scripts/import_json_knowledge.py <path> [--pattern "*.json"] [--deep-scan]
```

`<path>` may be a single `.json` file, a folder (scanned recursively), or a
`.zip` archive. No file-count cap — this is the intended path for tens of
thousands of files. Wires the exact same production embedding
model/ChromaDB/Knowledge Repository the live API uses.

---

## 6. Package layout

```
app/knowledge/bulk_import/
├── models.py            ImportOutcome, ImportItemResult, ImportReport
├── exceptions.py         BulkImportItemError, ZipSlipError, ImportSizeLimitExceededError
├── sources.py             iter_files / iter_folder / iter_zip -> ImportSourceItem | SkippedSourceItem
├── validation.py          parse_and_validate_cko
├── duplicate_index.py      DuplicateIndex
└── service.py               JsonKnowledgeImportService
```

---

## 7. Running the tests

```sh
cd apps/intelligence

pytest tests/knowledge/bulk_import/ tests/retrieval/test_retrieval_service_index_many_tolerant.py tests/api/v1/test_knowledge_import_endpoint.py -v
```
