"""
AcquisitionProcessor — drives one document through the full Knowledge
Acquisition Platform pipeline:

    Upload -> Validation -> Classification -> Extraction -> Cleaning ->
    Curriculum Detection -> Knowledge Object Generation ->
    Quality Validation -> (Human Review) -> Repository

Extraction, Cleaning, and Curriculum Detection are **not** reimplemented
here — they run via an injected ``app.pipeline.services.PipelineService``
(one call: ``process_file()`` already chains all three). Knowledge Object
Generation runs via an injected ``app.knowledge.generator.CKOGenerator``.
Quality Validation runs via an injected ``app.quality.validators.
BaseQualityGate``, fed by signals this class translates from the pipeline
and generation results (see the module-level ``_*_signals`` functions) —
``app.quality`` itself never imports ``app.pipeline`` or
``app.knowledge.generator`` (see ``app/quality/README.md``).

A job's lifecycle status only ever advances forward (see
``LifecycleStateMachine``); a job that fails at any stage stops advancing
and records why in ``errors`` — it is never deleted or hidden.
"""

from __future__ import annotations

from pathlib import Path

from app.acquisition.classification.classifier import (
    BaseDocumentClassifier,
    FilenameDocumentClassifier,
)
from app.acquisition.jobs.exceptions import JobNotFoundError
from app.acquisition.jobs.memory import InMemoryJobRepository
from app.acquisition.jobs.repository import BaseJobRepository
from app.acquisition.models.lifecycle import (
    LifecycleState,
    LifecycleStateMachine,
    LifecycleTransition,
)
from app.acquisition.models.models import AcquisitionJob
from app.acquisition.upload.uploader import BaseUploader, FilesystemUploader
from app.acquisition.validation.cko_duplicates import (
    BaseCKODuplicateDetector,
    ContentSimilarityDuplicateDetector,
)
from app.acquisition.validation.duplicates import BaseDuplicateDetector, ChecksumDuplicateDetector
from app.acquisition.validation.validator import BaseUploadValidator, UploadValidator
from app.knowledge.generator.generator import CKOGenerator, DocumentGenerationResult
from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.knowledge.repository.memory.repository import InMemoryKnowledgeRepository
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.pipeline.models import ExtractionStatus
from app.pipeline.services.pipeline_service import PipelineService
from app.pipeline.transformers.intermediate import IntermediateDocument
from app.quality.review.models import ReviewDecision
from app.quality.review.service import ReviewService
from app.quality.scoring.models import (
    ApprovalThresholds,
    ClassificationSignals,
    ExtractionSignals,
    MetadataSignals,
    QualityScoringInput,
)
from app.quality.validators.gate import BaseQualityGate, QualityGate
from app.retrieval.services.retrieval_service import RetrievalService
from app.retrieval.vectorstore.exceptions import DuplicateVectorError
from app.utils.logging import get_logger

logger = get_logger(__name__)

_UNKNOWN = "unknown"


def _extraction_signals(document: IntermediateDocument) -> ExtractionSignals:
    """
    Translate ``IntermediateDocument.source`` into ``ExtractionSignals``.

    Non-paginated formats (plain text) report ``total_pages == 0``;
    treated as one logical page so the ratio below stays meaningful.
    """
    total_pages = document.source.total_pages or 1
    warning_count = len(document.source.extraction_warnings)
    if document.source.extraction_status == ExtractionStatus.PARTIAL:
        content_pages = max(0, total_pages - warning_count)
    else:
        content_pages = total_pages
    return ExtractionSignals(
        total_pages=total_pages,
        content_pages=content_pages,
        extraction_warnings=warning_count,
    )


def _classification_signals(document: IntermediateDocument) -> ClassificationSignals:
    """Translate ``IntermediateDocument``'s curriculum-aware fields into ``ClassificationSignals``."""
    fields = [document.education_level, document.class_level, document.subject, document.document_type]
    detected = sum(1 for field in fields if str(field.value) != _UNKNOWN)
    confidence_notes = list(document.curriculum_metadata.confidence_notes) if document.curriculum_metadata else []
    return ClassificationSignals(total_fields=len(fields), detected_fields=detected, confidence_notes=confidence_notes)


def _metadata_signals(generation_result: DocumentGenerationResult) -> MetadataSignals:
    """Translate ``DocumentGenerationResult`` into ``MetadataSignals``."""
    ckos = generation_result.ckos
    return MetadataSignals(
        total_ckos_attempted=len(generation_result.outcomes),
        ckos_generated=len(ckos),
        ckos_with_learning_outcomes=sum(1 for cko in ckos if cko.topic.learning_outcomes),
        ckos_with_assessment_items=sum(1 for cko in ckos if cko.assessment_items),
    )


class AcquisitionProcessor:
    def __init__(
        self,
        uploader: BaseUploader | None = None,
        upload_validator: BaseUploadValidator | None = None,
        classifier: BaseDocumentClassifier | None = None,
        duplicate_detector: BaseDuplicateDetector | None = None,
        pipeline_service: PipelineService | None = None,
        cko_generator: CKOGenerator | None = None,
        quality_gate: BaseQualityGate | None = None,
        thresholds: ApprovalThresholds | None = None,
        job_repository: BaseJobRepository | None = None,
        review_service: ReviewService | None = None,
        knowledge_repository: KnowledgeRepository | None = None,
        retrieval_service: RetrievalService | None = None,
        cko_duplicate_detector: BaseCKODuplicateDetector | None = None,
    ) -> None:
        self._jobs = job_repository or InMemoryJobRepository()
        self._uploader = uploader or FilesystemUploader()
        self._upload_validator = upload_validator or UploadValidator()
        self._classifier = classifier or FilenameDocumentClassifier()
        self._duplicate_detector = duplicate_detector or ChecksumDuplicateDetector(self._jobs)
        self._pipeline = pipeline_service or PipelineService()
        self._generator = cko_generator or CKOGenerator()
        self._quality_gate = quality_gate or QualityGate()
        self._thresholds = thresholds or ApprovalThresholds()
        self._review_service = review_service or ReviewService()
        self._knowledge_repository = knowledge_repository or InMemoryKnowledgeRepository()
        self._retrieval_service = retrieval_service
        self._cko_duplicate_detector = cko_duplicate_detector or ContentSimilarityDuplicateDetector()

    @property
    def job_repository(self) -> BaseJobRepository:
        return self._jobs

    # ── Main pipeline ──────────────────────────────────────────────────────

    def process(self, path: Path | str, *, batch_id: str | None = None) -> AcquisitionJob:
        """Run one document through the full pipeline, never raising for expected failures."""
        upload = self._uploader.upload(path)
        job = self._jobs.create(AcquisitionJob(batch_id=batch_id, upload=upload))

        existing_job_id = self._duplicate_detector.find_existing(upload.checksum)
        if existing_job_id is not None and existing_job_id != job.job_id:
            return self._fail(job, [f"Duplicate of already-ingested job '{existing_job_id}' (checksum match)."])

        validation_errors = self._upload_validator.validate(upload)
        if validation_errors:
            return self._fail(job, validation_errors)
        job = self._jobs.update(self._advance(job, LifecycleState.VALIDATED))

        classification = self._classifier.classify(upload)
        job = self._jobs.update(job.model_copy(update={"detected_format": classification.detected_format}))

        pipeline_result = self._pipeline.process_file(upload.stored_path)
        if not pipeline_result.is_successful or pipeline_result.document is None:
            return self._fail(job, pipeline_result.errors or ["Pipeline processing produced no document."])
        document = pipeline_result.document

        job = self._jobs.update(self._advance(job, LifecycleState.EXTRACTED))
        job = self._jobs.update(self._advance(job, LifecycleState.CLEANED))
        job = self._jobs.update(self._advance(job, LifecycleState.DETECTED))

        generation_result = self._generator.generate(document)
        if not generation_result.ckos:
            errors = generation_result.document_errors or ["No Knowledge Objects were generated from this document."]
            return self._fail(job, errors)

        duplicate_errors, duplicate_warnings = self._check_cko_duplicates(generation_result.ckos)
        if duplicate_errors:
            return self._fail(job, duplicate_errors)

        job = job.model_copy(
            update={"generated_ckos": generation_result.ckos, "warnings": [*job.warnings, *duplicate_warnings]}
        )
        job = self._jobs.update(self._advance(job, LifecycleState.GENERATED))

        scoring_input = QualityScoringInput(
            extraction=_extraction_signals(document),
            classification=_classification_signals(document),
            metadata=_metadata_signals(generation_result),
        )
        gate_result = self._quality_gate.evaluate(scoring_input, self._thresholds)
        job = job.model_copy(
            update={"quality_score": gate_result.score, "warnings": [*job.warnings, *gate_result.reasons]}
        )
        job = self._jobs.update(self._advance(job, LifecycleState.PENDING_REVIEW))

        logger.info(
            "acquisition_processor.pending_review",
            job_id=job.job_id,
            ckos_generated=len(job.generated_ckos),
            quality_passed=gate_result.passed,
        )
        return job

    # ── Human review / post-approval lifecycle ────────────────────────────

    def approve(self, job_id: str, *, reviewer_id: str | None = None, notes: str | None = None) -> AcquisitionJob:
        """Record an APPROVED review, advance to APPROVED, and persist every generated CKO — the Repository step."""
        job = self._require_job(job_id)
        self._review_service.submit_review(
            job_id, decision=ReviewDecision.APPROVED, reviewer_id=reviewer_id, notes=notes, quality_score=job.quality_score
        )
        job = self._jobs.update(self._advance(job, LifecycleState.APPROVED))
        for cko in job.generated_ckos:
            self._knowledge_repository.save(cko)
        return job

    def reject(self, job_id: str, *, reviewer_id: str | None = None, notes: str | None = None) -> AcquisitionJob:
        """Record a REJECTED review. The job stays at PENDING_REVIEW — see the package README."""
        job = self._require_job(job_id)
        self._review_service.submit_review(
            job_id, decision=ReviewDecision.REJECTED, reviewer_id=reviewer_id, notes=notes, quality_score=job.quality_score
        )
        return job

    def request_changes(self, job_id: str, *, reviewer_id: str | None = None, notes: str | None = None) -> AcquisitionJob:
        """Record a CHANGES_REQUESTED review. The job stays at PENDING_REVIEW."""
        job = self._require_job(job_id)
        self._review_service.submit_review(
            job_id,
            decision=ReviewDecision.CHANGES_REQUESTED,
            reviewer_id=reviewer_id,
            notes=notes,
            quality_score=job.quality_score,
        )
        return job

    def mark_embedded(self, job_id: str) -> AcquisitionJob:
        """
        Advance to EMBEDDED, indexing every generated CKO into the vector
        store via the injected RetrievalService — the pipeline's
        "Embedding Generation -> ChromaDB" steps.

        If no RetrievalService was injected (the default), this only
        advances the lifecycle state — preserves this method's original,
        disclosed behaviour for callers that don't need real indexing
        (e.g. most existing tests), per the package README.
        """
        job = self._require_job(job_id)
        if self._retrieval_service is not None:
            for cko in job.generated_ckos:
                try:
                    self._retrieval_service.index_cko(cko)
                except DuplicateVectorError:
                    logger.info("acquisition_processor.cko_already_indexed", cko_id=cko.cko_id, job_id=job_id)
        return self._jobs.update(self._advance(job, LifecycleState.EMBEDDED))

    def publish(self, job_id: str) -> AcquisitionJob:
        """Advance to PUBLISHED."""
        return self._jobs.update(self._advance(self._require_job(job_id), LifecycleState.PUBLISHED))

    def archive(self, job_id: str) -> AcquisitionJob:
        """Advance to ARCHIVED."""
        return self._jobs.update(self._advance(self._require_job(job_id), LifecycleState.ARCHIVED))

    # ── Internal helpers ───────────────────────────────────────────────────

    def _check_cko_duplicates(self, ckos: list[CanonicalKnowledgeObject]) -> tuple[list[str], list[str]]:
        """
        Compare every newly generated CKO against CKOs already in the
        Knowledge Repository and its own siblings generated from the same
        document. Exact content duplicates are returned as errors (block
        ingestion, mirroring the file-checksum duplicate check at upload
        time); near-duplicates are returned as warnings for the human
        reviewer at PENDING_REVIEW to judge — never used to silently block
        a job, per the package's quality-validation philosophy.
        """
        errors: list[str] = []
        warnings: list[str] = []
        already_known = self._knowledge_repository.list()
        for index, cko in enumerate(ckos):
            candidates = [*already_known, *ckos[:index]]
            finding = self._cko_duplicate_detector.find_duplicate(cko, candidates)
            if finding is None:
                continue
            if finding.kind == "exact_checksum":
                errors.append(
                    f"Generated Knowledge Object for '{cko.display_title}' is an exact content "
                    f"duplicate of already-known CKO '{finding.matched_cko_id}'."
                )
            else:
                warnings.append(
                    f"Generated Knowledge Object for '{cko.display_title}' is a likely near-duplicate "
                    f"({finding.similarity:.0%} similar) of CKO '{finding.matched_cko_id}'."
                )
        return errors, warnings

    def _advance(self, job: AcquisitionJob, target: LifecycleState, *, note: str | None = None) -> AcquisitionJob:
        new_status = LifecycleStateMachine.transition(job.status, target)
        transition = LifecycleTransition(state=new_status, note=note)
        return job.model_copy(update={"status": new_status, "history": [*job.history, transition]})

    def _fail(self, job: AcquisitionJob, errors: list[str]) -> AcquisitionJob:
        updated = job.model_copy(update={"errors": [*job.errors, *errors]})
        return self._jobs.update(updated)

    def _require_job(self, job_id: str) -> AcquisitionJob:
        job = self._jobs.get_by_id(job_id)
        if job is None:
            raise JobNotFoundError(job_id)
        return job
