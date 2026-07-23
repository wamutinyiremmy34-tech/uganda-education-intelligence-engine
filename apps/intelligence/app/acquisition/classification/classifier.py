"""
BaseDocumentClassifier — abstract contract for pre-extraction document
classification.

This runs *before* extraction, so it can only work from what's already
known about the upload (filename, extension) — it cannot see document
content yet. It reuses ``app.pipeline.models.DocumentFormat``/
``DocumentType`` (not a second, parallel vocabulary) and produces a
best-effort *hint* only: the authoritative curriculum metadata (including
the real ``document_type``) comes from
``app.pipeline.detectors.curriculum.CurriculumMetadataDetector`` later,
after extraction and cleaning ("Curriculum Detection" in the pipeline
diagram) — this hint is never used to override that later result.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from pydantic import BaseModel

from app.acquisition.models.models import UploadedDocument
from app.pipeline.models import DocumentFormat, DocumentType

_FILENAME_KEYWORDS: dict[str, DocumentType] = {
    "syllabus": DocumentType.SYLLABUS,
    "scheme_of_work": DocumentType.SCHEME_OF_WORK,
    "scheme-of-work": DocumentType.SCHEME_OF_WORK,
    "schemeofwork": DocumentType.SCHEME_OF_WORK,
    "lesson_plan": DocumentType.LESSON_PLAN,
    "lessonplan": DocumentType.LESSON_PLAN,
    "textbook": DocumentType.TEXTBOOK,
    "past_paper": DocumentType.PAST_PAPER,
    "pastpaper": DocumentType.PAST_PAPER,
    "marking_scheme": DocumentType.MARKING_SCHEME,
    "markingscheme": DocumentType.MARKING_SCHEME,
    "study_guide": DocumentType.STUDY_GUIDE,
    "studyguide": DocumentType.STUDY_GUIDE,
    "resource_sheet": DocumentType.RESOURCE_SHEET,
    "resource": DocumentType.RESOURCE_SHEET,
}


class DocumentClassification(BaseModel):
    """A pre-extraction, filename-based classification hint."""

    model_config = {"frozen": True}

    detected_format: DocumentFormat
    filename_hint_document_type: DocumentType


class BaseDocumentClassifier(ABC):
    """Abstract contract: classify an upload before extraction runs."""

    @abstractmethod
    def classify(self, upload: UploadedDocument) -> DocumentClassification:
        """Return a best-effort, pre-extraction ``DocumentClassification`` for *upload*."""
        ...


class FilenameDocumentClassifier(BaseDocumentClassifier):
    """Classifies purely from the upload's filename and extension — no content is read."""

    def classify(self, upload: UploadedDocument) -> DocumentClassification:
        name = Path(upload.original_filename)
        suffix = name.suffix.lower().lstrip(".")
        try:
            detected_format = DocumentFormat(suffix)
        except ValueError:
            detected_format = DocumentFormat.UNKNOWN

        stem_lower = name.stem.lower()
        document_type = DocumentType.UNKNOWN
        for keyword, candidate in _FILENAME_KEYWORDS.items():
            if keyword in stem_lower:
                document_type = candidate
                break

        return DocumentClassification(detected_format=detected_format, filename_hint_document_type=document_type)
