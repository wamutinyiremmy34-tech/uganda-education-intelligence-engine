#!/usr/bin/env python
"""
CLI: bulk-import already-generated Canonical Knowledge Object JSON files
directly into the Knowledge Repository and ChromaDB — Validate, Detect
Duplicates, Save, Embed, Index — then print an import report.

Unlike ``scripts/ingest_folder.py`` (which runs raw PDF/DOCX/TXT/Markdown
documents through the full document-extraction + CKO-generation pipeline),
this script's input is already-structured CKO JSON — it skips extraction
and generation entirely. Use this script for bulk-loading a large
collection of curriculum JSON files; use ``POST /api/v1/knowledge/import-json``
for small/medium ad-hoc imports through a future Super Admin portal (that
endpoint caps the file count per request — this script has no such cap,
so it's the intended path for tens of thousands of files).

Usage::

    python scripts/import_json_knowledge.py <path> [--pattern "*.json"] [--deep-scan]

*path* may be a single ``.json`` file, a folder of ``.json`` files (scanned
recursively), or a ``.zip`` archive of ``.json`` files.

Wires the exact same production ``RetrievalService``/``KnowledgeRepository``
construction ``app.api.dependencies.tutor`` uses for the live API (no
second embedding model or ChromaDB client).
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Iterable
from pathlib import Path

from app.config.settings import get_settings
from app.knowledge.bulk_import import sources
from app.knowledge.bulk_import.models import ImportReport
from app.knowledge.bulk_import.service import JsonKnowledgeImportService
from app.knowledge.bulk_import.sources import SourceEvent
from app.knowledge.repository.filesystem.repository import FilesystemKnowledgeRepository
from app.retrieval.embeddings.cache import CachedEmbeddingProvider
from app.retrieval.embeddings.sentence_transformer import SentenceTransformerEmbeddingProvider
from app.retrieval.services.retrieval_service import RetrievalService
from app.retrieval.vectorstore.chroma import ChromaVectorStore


def build_service(*, deep_duplicate_scan: bool) -> JsonKnowledgeImportService:
    """Wire a JsonKnowledgeImportService against the real, persistent embedding model/ChromaDB/Knowledge Repository."""
    settings = get_settings()
    embedding_provider = CachedEmbeddingProvider(
        SentenceTransformerEmbeddingProvider(settings.EMBEDDING_MODEL_NAME),
        max_size=settings.EMBEDDING_CACHE_SIZE,
    )
    knowledge_repository = FilesystemKnowledgeRepository(settings.KNOWLEDGE_REPOSITORY_DIRECTORY)
    vector_store = ChromaVectorStore(settings.CHROMA_PERSIST_DIRECTORY)
    retrieval_service = RetrievalService(embedding_provider, vector_store, knowledge_repository)
    return JsonKnowledgeImportService(
        knowledge_repository,
        retrieval_service,
        embedding_batch_size=settings.IMPORT_EMBEDDING_BATCH_SIZE,
        deep_duplicate_scan=deep_duplicate_scan,
    )


def _events_for(path: Path, pattern: str) -> Iterable[SourceEvent]:
    if path.is_dir():
        return sources.iter_folder(path, pattern=pattern)
    if path.suffix.lower() == ".zip":
        settings = get_settings()
        return sources.iter_zip(
            path.read_bytes(),
            max_uncompressed_total=settings.MAX_IMPORT_ZIP_UNCOMPRESSED_BYTES,
            max_uncompressed_per_file=settings.MAX_IMPORT_FILE_UNCOMPRESSED_BYTES,
            max_entries=settings.MAX_IMPORT_ZIP_ENTRY_COUNT,
        )
    return sources.iter_files([path])


def _print_report(report: ImportReport) -> None:
    # Plain ASCII rather than Unicode box-drawing characters: Windows
    # consoles/pipes default to a non-UTF-8 codepage (e.g. cp1252) unless
    # PYTHONUTF8/PYTHONIOENCODING is set, and would otherwise crash with a
    # UnicodeEncodeError on this line before any report is ever printed.
    print("\n-- JSON Knowledge Import report --------------------")
    print(f"Total files:            {report.total_files}")
    print(f"Imported:               {report.imported}")
    print(f"Duplicates skipped:     {report.duplicates}")
    print(f"Invalid:                {report.invalid}")
    print(f"Embedding failures:     {report.embedding_failures}")
    print(f"Indexing failures:      {report.indexing_failures}")
    print(f"Database failures:      {report.database_failures}")
    print(f"Duration (s):           {report.duration_seconds:.2f}")
    print(f"Avg time / file (s):    {report.average_processing_time_seconds:.4f}")
    print(f"Success:                {report.success}")
    for item in report.items:
        if item.outcome.value != "imported":
            print(f"  - [{item.outcome.value}] {item.source_name}: {item.detail}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Bulk-import Canonical Knowledge Object JSON files.")
    parser.add_argument("path", type=Path, help="A .json file, a folder of .json files, or a .zip archive.")
    parser.add_argument("--pattern", default="*.json", help="Glob pattern within a folder (default: '*.json').")
    parser.add_argument(
        "--deep-scan",
        action="store_true",
        help="Also check content-hash duplicates against every already-stored CKO (expensive at scale; off by default).",
    )
    args = parser.parse_args()

    if not args.path.exists():
        print(f"Path does not exist: {args.path}", file=sys.stderr)
        return 1

    service = build_service(deep_duplicate_scan=args.deep_scan)
    print(f"Importing '{args.path}' (pattern='{args.pattern}', deep_scan={args.deep_scan})...")

    events = _events_for(args.path, args.pattern)
    report = service.import_items(events)
    _print_report(report)

    return 0 if report.database_failures == 0 and report.embedding_failures == 0 and report.indexing_failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
