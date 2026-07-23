"""
KnowledgeService — end-to-end facade from a source file to validated CKOs.

Bridges the document pipeline (``app.pipeline``) and the CKO generator
(``app.knowledge.generator``) behind a single call. Neither layer depends on
the other directly — this service is the only place that imports both — and
both collaborators are injected so it can be tested with stub pipelines or
generators.
"""

from __future__ import annotations

from pathlib import Path

from app.knowledge.generator.generator import CKOGenerator, DocumentGenerationResult
from app.pipeline.services.pipeline_service import PipelineService
from app.pipeline.transformers.intermediate import IntermediateDocument
from app.utils.logging import get_logger

logger = get_logger(__name__)


class KnowledgeService:
    """High-level entry point: source file or IntermediateDocument → CKOs."""

    def __init__(
        self,
        pipeline_service: PipelineService | None = None,
        generator: CKOGenerator | None = None,
    ) -> None:
        self._pipeline_service = pipeline_service or PipelineService()
        self._generator = generator or CKOGenerator()

    def generate_from_file(self, path: Path | str) -> DocumentGenerationResult:
        """
        Run the full document pipeline against *path* and generate CKOs from
        the resulting ``IntermediateDocument``.

        Never raises: pipeline failures (missing file, corrupt document, an
        unsupported extension, ...) are surfaced as
        ``DocumentGenerationResult.document_errors``, matching the
        generator's own never-raise contract.
        """
        pipeline_result = self._pipeline_service.process_file(path)

        if not pipeline_result.is_successful or pipeline_result.document is None:
            errors = pipeline_result.errors or [
                "Pipeline did not produce an intermediate document."
            ]
            logger.warning(
                "knowledge_service.pipeline_failed",
                source_path=pipeline_result.source_path,
                errors=errors,
            )
            return DocumentGenerationResult(
                source_path=pipeline_result.source_path,
                document_errors=errors,
            )

        return self._generator.generate(pipeline_result.document)

    def generate_from_document(
        self, document: IntermediateDocument
    ) -> DocumentGenerationResult:
        """Generate CKOs from an already-built ``IntermediateDocument``."""
        return self._generator.generate(document)
