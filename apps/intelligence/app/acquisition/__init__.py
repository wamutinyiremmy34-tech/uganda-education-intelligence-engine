"""
The Knowledge Acquisition Platform — document upload, validation,
classification, and orchestration of the existing extraction/cleaning/
curriculum-detection/generation pipeline through to quality scoring,
human review, and repository persistence. See ``README.md`` for the
full architecture and its relationship to ``app.pipeline``,
``app.knowledge.generator``, ``app.knowledge.repository``, and
``app.quality``.

No new AI reasoning, no Retrieval Layer changes, no Tutor Skill changes.
"""

from __future__ import annotations

from app.acquisition.classification.classifier import (
    BaseDocumentClassifier,
    DocumentClassification,
    FilenameDocumentClassifier,
)
from app.acquisition.jobs.exceptions import AcquisitionJobError, DuplicateJobError, JobNotFoundError
from app.acquisition.jobs.memory import InMemoryJobRepository
from app.acquisition.jobs.repository import BaseJobRepository
from app.acquisition.models.lifecycle import (
    InvalidTransitionError,
    LifecycleState,
    LifecycleStateMachine,
    LifecycleTransition,
)
from app.acquisition.models.models import AcquisitionJob, BatchJob, BatchProgress, UploadedDocument
from app.acquisition.processing.processor import AcquisitionProcessor
from app.acquisition.queue.job_queue import BaseJobQueue, InMemoryJobQueue
from app.acquisition.reports.duplicates import (
    DuplicateGroup,
    DuplicateReport,
    DuplicateReportBuilder,
)
from app.acquisition.reports.progress import BatchProgressReportBuilder
from app.acquisition.services.acquisition_service import AcquisitionService
from app.acquisition.upload.checksum import compute_checksum
from app.acquisition.upload.uploader import BaseUploader, FilesystemUploader
from app.acquisition.validation.duplicates import BaseDuplicateDetector, ChecksumDuplicateDetector
from app.acquisition.validation.validator import BaseUploadValidator, UploadValidator

__all__ = [
    "AcquisitionJob",
    "AcquisitionJobError",
    "AcquisitionProcessor",
    "AcquisitionService",
    "BaseDocumentClassifier",
    "BaseDuplicateDetector",
    "BaseJobQueue",
    "BaseJobRepository",
    "BaseUploadValidator",
    "BaseUploader",
    "BatchJob",
    "BatchProgress",
    "BatchProgressReportBuilder",
    "ChecksumDuplicateDetector",
    "DocumentClassification",
    "DuplicateGroup",
    "DuplicateJobError",
    "DuplicateReport",
    "DuplicateReportBuilder",
    "FilenameDocumentClassifier",
    "FilesystemUploader",
    "InMemoryJobQueue",
    "InMemoryJobRepository",
    "InvalidTransitionError",
    "JobNotFoundError",
    "LifecycleState",
    "LifecycleStateMachine",
    "LifecycleTransition",
    "UploadValidator",
    "UploadedDocument",
    "compute_checksum",
]
