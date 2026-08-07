"""
JsonKnowledgeImportService — the Bulk JSON Import Engine's orchestrator.

Pipeline per item: parse + validate JSON/CKO schema -> duplicate check ->
accumulate into a batch -> per full batch: save to the Knowledge Repository,
then embed + index the successfully-saved CKOs into ChromaDB via
``RetrievalService.index_many_tolerant`` (batched embedding, per-item
indexing isolation — see ``app.retrieval.services.retrieval_service``).

At most one batch's worth of parsed CKOs is ever resident in memory —
``import_items`` consumes its input lazily and never materialises the
whole run's items into a list. A per-item problem (invalid JSON, a
duplicate, a failed save, a failed embed/index) is recorded and the run
continues; only ``ImportSizeLimitExceededError`` (propagated from
``sources.iter_zip``) aborts a run outright.
"""

from __future__ import annotations

import time
from collections.abc import Iterable

from app.knowledge.bulk_import.duplicate_index import DuplicateIndex
from app.knowledge.bulk_import.exceptions import BulkImportItemError
from app.knowledge.bulk_import.models import ImportItemResult, ImportOutcome, ImportReport
from app.knowledge.bulk_import.sources import SkippedSourceItem, SourceEvent
from app.knowledge.bulk_import.validation import parse_and_validate_cko
from app.knowledge.repository.exceptions.exceptions import CKOValidationError, DuplicateCKOError
from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.retrieval.services.retrieval_service import RetrievalService
from app.utils.logging import get_logger

logger = get_logger(__name__)

DEFAULT_EMBEDDING_BATCH_SIZE = 100


class JsonKnowledgeImportService:
    """Bulk-imports already-generated CKO JSON into the Knowledge Repository and ChromaDB."""

    def __init__(
        self,
        repository: KnowledgeRepository,
        retrieval_service: RetrievalService,
        *,
        embedding_batch_size: int = DEFAULT_EMBEDDING_BATCH_SIZE,
        deep_duplicate_scan: bool = False,
    ) -> None:
        self._repository = repository
        self._retrieval = retrieval_service
        self._batch_size = max(1, embedding_batch_size)
        self._deep_scan = deep_duplicate_scan

    def import_items(self, items: Iterable[SourceEvent]) -> ImportReport:
        logger.info("bulk_import.started", deep_duplicate_scan=self._deep_scan, batch_size=self._batch_size)
        start = time.monotonic()

        duplicate_index = DuplicateIndex(self._repository, deep_scan=self._deep_scan)

        total_files = 0
        duplicates = 0
        invalid = 0
        embedding_failures = 0
        indexing_failures = 0
        database_failures = 0
        imported_cko_ids: list[str] = []
        results: list[ImportItemResult] = []

        pending_batch: list[CanonicalKnowledgeObject] = []
        pending_names: dict[str, str] = {}

        def flush_batch() -> None:
            nonlocal database_failures, embedding_failures, indexing_failures
            if not pending_batch:
                return

            saved: list[CanonicalKnowledgeObject] = []
            for cko in pending_batch:
                try:
                    self._repository.save(cko)
                except (DuplicateCKOError, CKOValidationError) as exc:
                    database_failures += 1
                    results.append(
                        ImportItemResult(
                            source_name=pending_names[cko.cko_id],
                            cko_id=cko.cko_id,
                            outcome=ImportOutcome.DATABASE_FAILED,
                            detail=str(exc),
                        )
                    )
                    logger.warning("bulk_import.database_failed", cko_id=cko.cko_id, error=str(exc))
                else:
                    saved.append(cko)
            logger.info("bulk_import.db_insert_completed", batch_size=len(saved))

            if saved:
                index_result = self._retrieval.index_many_tolerant(saved)
                logger.info(
                    "bulk_import.embedding_completed",
                    batch_size=len(saved),
                    embedding_failures=len(index_result.embedding_failed),
                )
                for cko in saved:
                    source_name = pending_names[cko.cko_id]
                    if cko.cko_id in index_result.indexed_ids:
                        imported_cko_ids.append(cko.cko_id)
                        results.append(
                            ImportItemResult(source_name=source_name, cko_id=cko.cko_id, outcome=ImportOutcome.IMPORTED)
                        )
                    elif cko.cko_id in index_result.embedding_failed:
                        embedding_failures += 1
                        results.append(
                            ImportItemResult(
                                source_name=source_name,
                                cko_id=cko.cko_id,
                                outcome=ImportOutcome.EMBEDDING_FAILED,
                                detail=index_result.embedding_failed[cko.cko_id],
                            )
                        )
                    else:
                        indexing_failures += 1
                        reason = index_result.indexing_failed.get(cko.cko_id, "indexing failed for an unknown reason")
                        results.append(
                            ImportItemResult(
                                source_name=source_name,
                                cko_id=cko.cko_id,
                                outcome=ImportOutcome.INDEXING_FAILED,
                                detail=reason,
                            )
                        )
                logger.info(
                    "bulk_import.chroma_indexing_completed",
                    indexed=len(index_result.indexed_ids),
                    indexing_failed=len(index_result.indexing_failed),
                )

            pending_batch.clear()
            pending_names.clear()

        for event in items:
            total_files += 1

            if isinstance(event, SkippedSourceItem):
                invalid += 1
                results.append(
                    ImportItemResult(source_name=event.name, outcome=ImportOutcome.INVALID, detail=event.reason)
                )
                logger.warning("bulk_import.validation_failed", source=event.name, reason=event.reason)
                continue

            try:
                cko = parse_and_validate_cko(event.raw_bytes)
            except BulkImportItemError as exc:
                invalid += 1
                results.append(
                    ImportItemResult(source_name=event.name, outcome=ImportOutcome.INVALID, detail=exc.reason)
                )
                logger.warning("bulk_import.validation_failed", source=event.name, reason=exc.reason)
                continue

            duplicate_reason = duplicate_index.check(cko)
            if duplicate_reason is not None:
                duplicates += 1
                results.append(
                    ImportItemResult(
                        source_name=event.name, cko_id=cko.cko_id, outcome=ImportOutcome.DUPLICATE, detail=duplicate_reason
                    )
                )
                logger.info(
                    "bulk_import.duplicate_skipped", source=event.name, cko_id=cko.cko_id, reason=duplicate_reason
                )
                continue

            pending_batch.append(cko)
            pending_names[cko.cko_id] = event.name
            if len(pending_batch) >= self._batch_size:
                flush_batch()

        flush_batch()

        duration = time.monotonic() - start
        report = ImportReport.build(
            total_files=total_files,
            imported_cko_ids=imported_cko_ids,
            duplicates=duplicates,
            invalid=invalid,
            embedding_failures=embedding_failures,
            indexing_failures=indexing_failures,
            database_failures=database_failures,
            duration_seconds=duration,
            items=results,
        )
        logger.info(
            "bulk_import.finished",
            total_files=report.total_files,
            imported=report.imported,
            duplicates=report.duplicates,
            invalid=report.invalid,
            embedding_failures=report.embedding_failures,
            indexing_failures=report.indexing_failures,
            database_failures=report.database_failures,
            duration_seconds=report.duration_seconds,
        )
        return report
