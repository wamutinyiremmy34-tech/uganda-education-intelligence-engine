# Retrieval Layer

> Student question → embedding → vector similarity search → top-k Canonical
> Knowledge Objects. No LLM is called anywhere in this package, and no
> answers are generated — this is retrieval only.

---

## Table of Contents

1. [Architecture](#1-architecture)
2. [Embedding architecture](#2-embedding-architecture)
3. [Vector database](#3-vector-database)
4. [Retrieval flow](#4-retrieval-flow)
5. [Package layout](#5-package-layout)
6. [Quick-start example](#6-quick-start-example)
7. [Future reranking](#7-future-reranking)
8. [A note on `app/storage/vector/`](#8-a-note-on-appstoragevector)
9. [Running the tests](#9-running-the-tests)

---

## 1. Architecture

```
Student question ("How do I add two fractions?")
        │
        ▼
BaseEmbeddingProvider.embed_text(question)          embeddings/
        │   SentenceTransformerEmbeddingProvider
        │   (BAAI/bge-small-en-v1.5, 384-dim, local, no LLM)
        ▼
EmbeddingResult.vector
        │
        ▼
BaseVectorStore.search(collection, vector, top_k, where)   vectorstore/
        │   ChromaVectorStore (persisted locally via chromadb.PersistentClient)
        ▼
list[VectorSearchMatch]   (id, text, cosine similarity score, metadata)
        │
        ▼
Retriever.retrieve(query)                            retriever/
        │   resolves each match.id → KnowledgeRepository.get_by_id()
        │   (stale matches — id no longer in the repository — are
        │    skipped with a warning, not raised)
        ▼
RetrievalResult                                       models/
        items: list[RetrievedItem]   — CKO + score + rank + metadata
        candidates_searched: int

RetrievalService                                      services/
        the facade tying all of the above together:
        index_cko() / index_many() / reindex_cko() / remove_cko() / retrieve() / count()

BaseReranker                                          ranking/
        architecture only — no concrete reranker exists yet (§7)
```

Indexing granularity is **one vector per CKO** (using
`CanonicalKnowledgeObject.to_retrieval_text()`, already designed for exactly
this purpose), not sub-document chunks — matching the task's own flow
description ending in "Top-k Canonical Knowledge Objects," not "top-k
chunks."

---

## 2. Embedding architecture

`BaseEmbeddingProvider` is the abstract contract (`embeddings/base.py`):
`model_name`, `dimensions`, `embed_text()`, `embed_documents()`.

**Deliberately synchronous** (`def`, not `async def`) — unlike
`app.engine.llm.base.BaseLLM`. Local embedding inference is CPU/GPU-bound
compute, not network I/O; there is nothing to `await`. `BaseLLM` is async
because it wraps a genuine remote API call — wrapping a blocking local
model call in `async def` without offloading it to a thread would be
misleading, so this contract stays synchronous.

**`embed_text()` vs `embed_documents()` are asymmetric on purpose.**
`SentenceTransformerEmbeddingProvider`'s default model,
`BAAI/bge-small-en-v1.5`, is an asymmetric retrieval model: its own model
card instructs prefixing **query** text with
`"Represent this sentence for searching relevant passages: "` before
encoding, while passage/document text gets no prefix at all. `embed_text()`
(queries) applies that prefix; `embed_documents()` (the corpus) does not.
Mixing them up — embedding a CKO with `embed_text()`, or a question with
`embed_documents()` — will silently degrade retrieval quality, since the
model was trained expecting this asymmetry.

Every vector is L2-normalised (`normalize_embeddings=True`), which is what
makes the vector store's cosine-distance-to-similarity conversion valid
(§3).

The model is loaded once at construction (a few seconds; downloads weights
from the Hugging Face Hub on first use — no network access is needed
afterward, weights are cached locally). Construct one instance and reuse it
— don't construct a new provider per request.

---

## 3. Vector database

`BaseVectorStore` is the abstract contract (`vectorstore/base.py`):
`create_collection()`, `add_documents()`, `update_documents()`,
`delete_documents()`, `search()`, `count()`.

`ChromaVectorStore` implements it against a **local, persistent** ChromaDB
client (`chromadb.PersistentClient`) — no external server/process required.
Every collection is configured for the cosine similarity space
(`"hnsw:space": "cosine"`); `search()` converts Chroma's returned cosine
*distance* into a similarity *score* via `score = 1 - distance`, so a
`VectorSearchMatch.score` of `1.0` means an exact match and scores trend
toward `0.0` (or below, for genuinely dissimilar vectors) as similarity
drops.

**Duplicate/not-found handling is enforced explicitly, not by Chroma
itself.** Chroma's raw `add()`/`update()` calls silently no-op on
duplicate/missing ids — they neither raise nor overwrite. That would make
"duplicate handling" undefined behavior, so `ChromaVectorStore` checks
existence via `collection.get(ids=...)` before delegating to Chroma:
`add_documents()` raises `DuplicateVectorError` for ids that already exist;
`update_documents()` raises `VectorNotFoundError` for ids that don't yet
exist — mirroring the `save()`/`update()` contract already used by
`app.knowledge.repository.KnowledgeRepository`, so the two subsystems read
consistently.

`search()`'s `where` parameter takes a flat metadata-equality dict (e.g.
`{"subject_area": "mathematics", "grade_or_year": "P5"}`); Chroma's own
query grammar requires exactly one top-level operator, so
`ChromaVectorStore` wraps 2+ conditions in `{"$and": [...]}` internally —
callers never need to know about that quirk.

---

## 4. Retrieval flow

```python
query = RetrievalQuery(
    text="How do I add two fractions with the same denominator?",
    top_k=3,
    filters=SearchFilter(subject_area=SubjectArea.MATHEMATICS),   # optional
)
result = retriever.retrieve(query)

for item in result.items:
    item.cko      # the CanonicalKnowledgeObject
    item.score    # similarity score — higher is more similar
    item.rank     # 1-based position in this result
    item.metadata # the vector store's stored metadata for this match
```

`RetrievalQuery.filters` reuses `app.knowledge.repository.models.SearchFilter`
— the exact same filter model the Knowledge Repository uses — translated
internally into the vector store's `where` clause
(`Retriever._filters_to_where`). `RetrievalService.cko_to_metadata()` is the
single place that decides what metadata gets stored per CKO at index time,
using the same field names `SearchFilter` uses, so a filter set on a query
always lines up with what was actually indexed.

A vector match whose id no longer resolves to a stored CKO (e.g. deleted
from the `KnowledgeRepository` after being indexed) is skipped with a
`retriever.stale_match` warning log — one stale index entry doesn't break
retrieval for everything else. `RetrievalResult.candidates_searched`
reports the raw vector-store match count (before that filtering), so
callers can tell "5 candidates existed, 4 resolved" from the result alone.

---

## 5. Package layout

```
app/retrieval/
├── models/models.py            EmbeddingResult, VectorDocument, VectorSearchMatch,
│                                 RetrievedItem, RetrievalQuery, RetrievalResult
├── embeddings/
│   ├── base.py                  BaseEmbeddingProvider (ABC)
│   └── sentence_transformer.py    SentenceTransformerEmbeddingProvider
├── vectorstore/
│   ├── base.py                   BaseVectorStore (ABC)
│   ├── chroma.py                  ChromaVectorStore
│   └── exceptions.py               VectorStoreError, CollectionNotFoundError,
│                                     DuplicateVectorError, VectorNotFoundError
├── retriever/retriever.py       Retriever
├── ranking/base.py               BaseReranker (ABC) — architecture only, §7
└── services/retrieval_service.py  RetrievalService (indexing + retrieval facade)
```

Tests live at `apps/intelligence/tests/retrieval/`, matching the location
every other subsystem's tests already use in this project (`tests/knowledge/`,
`tests/pipeline/`, `tests/evaluation/`, ...) and — critically — matching
`pyproject.toml`'s `testpaths = ["tests"]`, so `pytest` discovers them
automatically without extra configuration.

---

## 6. Quick-start example

```python
from pathlib import Path

from app.knowledge.objects.factory import CKORepository
from app.knowledge.repository import InMemoryKnowledgeRepository
from app.retrieval import RetrievalService, RetrievalQuery
from app.retrieval.embeddings import SentenceTransformerEmbeddingProvider
from app.retrieval.vectorstore import ChromaVectorStore

ckos = CKORepository.from_directory(Path("app/knowledge/objects/samples")).list_all()

repository = InMemoryKnowledgeRepository()
for cko in ckos:
    repository.save(cko)

service = RetrievalService(
    embedding_provider=SentenceTransformerEmbeddingProvider(),  # loads the model once
    vector_store=ChromaVectorStore("datasets/chroma"),          # persists to disk
    knowledge_repository=repository,
)
service.index_many(ckos)

result = service.retrieve(RetrievalQuery(text="What is a fraction?", top_k=3))
for item in result.items:
    print(f"{item.rank}. {item.cko.display_title}  (score={item.score:.3f})")
```

---

## 7. Future reranking

`BaseReranker` (`ranking/base.py`) defines the contract a reranking stage
will implement — `rerank(query_text, items) -> items` — but **no concrete
reranker exists yet**. This milestone is architecture only:

- No cross-encoder model is loaded.
- No LLM-as-judge call happens.
- No reranking runs anywhere in `Retriever` or `RetrievalService` today.

The intended integration point is additive: a future
`RetrievalService.retrieve()` (or a caller) would run the Retriever's
initial vector-similarity results through an injected `BaseReranker`
before returning them — the same dependency-injection shape already used
for `BaseEmbeddingProvider` and `BaseVectorStore`. Nothing in this
milestone needs to change to support that.

---

## 8. A note on `app/storage/vector/`

`app/storage/vector/` already existed as an empty placeholder package
(reserved for "ChromaDB / vector store (future)" per the intelligence
service's own README). This task's directory specification explicitly
named `app/retrieval/vectorstore/` as the implementation location, so
that's where `ChromaVectorStore` lives. `app/storage/vector/` was left
untouched — it remains an empty placeholder.

---

## 9. Running the tests

```sh
cd apps/intelligence

pytest tests/retrieval/ -v
pytest tests/retrieval/ --cov=app/retrieval --cov-report=term-missing
```

Loading the real embedding model takes a few seconds; the test suite loads
it **once** per session (`real_embedding_provider` is a session-scoped
fixture) rather than per test. Tests that only need orchestration coverage
(not real semantic behaviour) use a `FakeEmbeddingProvider` stub instead
and run instantly.
