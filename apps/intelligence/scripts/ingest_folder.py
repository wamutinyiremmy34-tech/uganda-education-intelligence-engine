#!/usr/bin/env python
"""
CLI: ingest every curriculum document in a folder through the full
Knowledge Acquisition Platform pipeline — Extract, Clean, Detect
curriculum metadata, Generate CKOs, Store, Embed, Index into ChromaDB —
then print a processing report.

Usage::

    python scripts/ingest_folder.py <folder> [--pattern "*.pdf"]

Wires the exact same production ``RetrievalService``/``KnowledgeRepository``
construction ``app.api.dependencies.tutor`` uses for the live API (no
second embedding model or ChromaDB client), via
``AcquisitionService.ingest_folder_auto()`` — the fully automatic,
no-human-review variant used by ``POST /knowledge/process`` too. A
document that fails outright, or generates CKOs that fail the quality
gate, is left for a human reviewer rather than silently dropped or
force-published — see ``app/acquisition/README.md``.

Deliberately not exposed as an HTTP endpoint: accepting an arbitrary
server filesystem path from an HTTP request is a path-traversal-adjacent
anti-pattern appropriate only for a trusted operator running this
directly, not for a public-ish API surface.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from app.acquisition.models.lifecycle import LifecycleState
from app.acquisition.processing.processor import AcquisitionProcessor
from app.acquisition.services.acquisition_service import AcquisitionService
from app.config.settings import get_settings
from app.knowledge.repository.filesystem.repository import FilesystemKnowledgeRepository
from app.retrieval.embeddings.cache import CachedEmbeddingProvider
from app.retrieval.embeddings.sentence_transformer import SentenceTransformerEmbeddingProvider
from app.retrieval.services.retrieval_service import RetrievalService
from app.retrieval.vectorstore.chroma import ChromaVectorStore


def build_service() -> AcquisitionService:
    """Wire an AcquisitionService against the real, persistent embedding model/ChromaDB/Knowledge Repository."""
    settings = get_settings()
    embedding_provider = CachedEmbeddingProvider(
        SentenceTransformerEmbeddingProvider(settings.EMBEDDING_MODEL_NAME),
        max_size=settings.EMBEDDING_CACHE_SIZE,
    )
    knowledge_repository = FilesystemKnowledgeRepository(settings.KNOWLEDGE_REPOSITORY_DIRECTORY)
    vector_store = ChromaVectorStore(settings.CHROMA_PERSIST_DIRECTORY)
    retrieval_service = RetrievalService(embedding_provider, vector_store, knowledge_repository)
    processor = AcquisitionProcessor(knowledge_repository=knowledge_repository, retrieval_service=retrieval_service)
    return AcquisitionService(processor=processor)


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest every curriculum document in a folder.")
    parser.add_argument("folder", type=Path, help="Folder containing curriculum documents (PDF/DOCX/TXT/Markdown).")
    parser.add_argument("--pattern", default="*", help="Glob pattern within the folder (default: '*').")
    args = parser.parse_args()

    if not args.folder.is_dir():
        print(f"Not a directory: {args.folder}", file=sys.stderr)
        return 1

    service = build_service()
    print(f"Ingesting '{args.folder}' (pattern='{args.pattern}')...")
    batch = service.ingest_folder_auto(args.folder, pattern=args.pattern)
    jobs = service.get_batch_jobs(batch.batch_id)

    embedded = [job for job in jobs if job.status == LifecycleState.EMBEDDED]
    needs_review = [job for job in jobs if job.status == LifecycleState.PENDING_REVIEW]
    failed = [job for job in jobs if job.is_failed]

    print("\n── Processing report ──────────────────────────────")
    print(f"Batch id:              {batch.batch_id}")
    print(f"Documents processed:   {len(jobs)}")
    print(f"Embedded (automatic):  {len(embedded)}  ({sum(len(job.generated_ckos) for job in embedded)} CKOs indexed)")
    print(f"Needs human review:    {len(needs_review)}  (quality gate did not pass)")
    print(f"Failed:                {len(failed)}")
    for job in failed:
        print(f"  - {job.upload.original_filename}: {'; '.join(job.errors)}")
    for job in needs_review:
        print(f"  - {job.upload.original_filename}: {'; '.join(job.warnings) or 'below quality threshold'}")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
