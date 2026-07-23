"""
IntermediateDocument — the structured output of the pipeline before CKO generation.

This model is the handoff point between the pipeline (extraction, cleaning,
detection) and the downstream CKO generation layer.  It is intentionally
richer than a raw string but simpler than a full CKO — it preserves document
structure without imposing curriculum semantics.

v2 adds curriculum-aware metadata fields:
  - education_level  (EducationLevelHint)
  - class_level      (ClassLevel)
  - subject          (SubjectHint)
  - document_type    (DocumentType)
  - detected_title   (str)
  - curriculum_metadata  (CurriculumMetadata — full inferred metadata object)

All new fields have defaults so existing callers that do not supply them
remain fully compatible.

``IntermediateDocumentBuilder`` constructs the model from pipeline outputs
and validates structural completeness.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field, model_validator

from app.pipeline.detectors.curriculum import CurriculumMetadata
from app.pipeline.detectors.headings import DetectedHeading
from app.pipeline.detectors.sections import DetectedSection
from app.pipeline.models import (
    ClassLevel,
    DocumentFormat,
    DocumentType,
    EducationLevelHint,
    ExtractionStatus,
    SectionType,
    SubjectHint,
)

# ── Source metadata ────────────────────────────────────────────────────────────

class DocumentSourceMetadata(BaseModel):
    """Provenance information for the source document."""

    model_config = {"frozen": True}

    source_path: str = Field(..., description="Absolute path to the source file.")
    format: DocumentFormat = Field(..., description="File format.")
    extraction_status: ExtractionStatus = Field(...)
    total_pages: int = Field(default=0, ge=0)
    encoding: str | None = Field(default=None)
    original_title: str | None = Field(default=None)
    original_author: str | None = Field(default=None)
    document_metadata: dict[str, Any] = Field(default_factory=dict)
    extraction_warnings: list[str] = Field(default_factory=list)
    processed_at: datetime = Field(
        default_factory=lambda: datetime.now(tz=UTC)
    )


# ── Section record for the intermediate document ───────────────────────────────

class IntermediateSection(BaseModel):
    """
    A classified section as it appears in the intermediate document.

    Immutable so that downstream consumers get a stable view.
    """

    model_config = {"frozen": True}

    heading: str | None = Field(
        default=None,
        description="Section heading text; None for the document preamble.",
    )
    section_type: SectionType = Field(...)
    body: str = Field(..., description="Cleaned section body text.")
    start_line: int = Field(default=0, ge=0)
    end_line: int = Field(default=0, ge=0)
    word_count: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def _auto_word_count(self) -> IntermediateSection:
        if self.word_count == 0 and self.body:
            # Use object.__setattr__ because the model is frozen
            object.__setattr__(self, "word_count", len(self.body.split()))
        return self


# ── Heading record ─────────────────────────────────────────────────────────────

class IntermediateHeading(BaseModel):
    """A detected heading entry in the flat heading index."""

    model_config = {"frozen": True}

    text: str
    level: str          # HeadingLevel value (string for JSON clarity)
    line_number: int
    detection_method: str


# ── Root intermediate document ─────────────────────────────────────────────────

class IntermediateDocument(BaseModel):
    """
    The structured intermediate representation of a processed curriculum document.

    Produced by ``IntermediateDocumentBuilder`` after extraction, cleaning,
    detection, and curriculum metadata inference.
    Consumed by the CKO generation layer.

    Fields
    ------
    title:             Inferred or extracted document title.
    source:            Provenance and extraction metadata.
    headings:          Flat ordered list of all detected headings.
    sections:          Ordered list of classified sections.
    cleaned_text:      The full cleaned text of the document.
    pipeline_version:  Version of the pipeline that produced this document.

    Curriculum-aware fields (new in v2)
    ------------------------------------
    detected_title:    Best available title inferred from content (may differ
                       from ``title`` which comes from file metadata).
    education_level:   Ugandan education level inferred from content.
    class_level:       Specific class/grade (P1–P7, S1–S6).
    subject:           Subject area inferred from content.
    document_type:     High-level document classification.
    curriculum_metadata: Full ``CurriculumMetadata`` object with all signals
                       and confidence notes.
    """

    model_config = {"frozen": True}

    # ── Core fields (unchanged) ───────────────────────────────────────────────
    title: str = Field(..., min_length=1)
    source: DocumentSourceMetadata
    headings: list[IntermediateHeading] = Field(default_factory=list)
    sections: list[IntermediateSection] = Field(default_factory=list)
    cleaned_text: str = Field(default="")
    pipeline_version: str = Field(default="1.0.0")

    # ── Curriculum-aware fields (v2) ──────────────────────────────────────────
    detected_title: str = Field(
        default="",
        description="Best title inferred from document content (may differ from file-metadata title).",
    )
    education_level: EducationLevelHint = Field(
        default=EducationLevelHint.UNKNOWN,
        description="Education level inferred from document content.",
    )
    class_level: ClassLevel = Field(
        default=ClassLevel.UNKNOWN,
        description="Specific class/grade (P1–P7, S1–S6) inferred from content.",
    )
    subject: SubjectHint = Field(
        default=SubjectHint.UNKNOWN,
        description="Subject area inferred from document content.",
    )
    document_type: DocumentType = Field(
        default=DocumentType.UNKNOWN,
        description="High-level document classification (syllabus, textbook, past paper, …).",
    )
    curriculum_metadata: CurriculumMetadata | None = Field(
        default=None,
        description="Full curriculum metadata object including all signals and confidence notes.",
    )

    # ── Convenience properties (all pre-existing) ─────────────────────────────

    @property
    def section_count(self) -> int:
        return len(self.sections)

    @property
    def heading_count(self) -> int:
        return len(self.headings)

    @property
    def word_count(self) -> int:
        return len(self.cleaned_text.split())

    @property
    def sections_by_type(self) -> dict[SectionType, list[IntermediateSection]]:
        """Group sections by their ``SectionType``."""
        result: dict[SectionType, list[IntermediateSection]] = {}
        for section in self.sections:
            result.setdefault(section.section_type, []).append(section)
        return result

    def get_sections(self, section_type: SectionType) -> list[IntermediateSection]:
        """Return all sections of a given type."""
        return [s for s in self.sections if s.section_type == section_type]

    def has_section(self, section_type: SectionType) -> bool:
        return any(s.section_type == section_type for s in self.sections)

    # ── Curriculum helpers (new in v2) ────────────────────────────────────────

    @property
    def is_curriculum_identified(self) -> bool:
        """True when at least education_level and subject are known."""
        return (
            self.education_level != EducationLevelHint.UNKNOWN
            and self.subject != SubjectHint.UNKNOWN
        )

    @property
    def curriculum_summary(self) -> str:
        """
        One-line human-readable summary of the detected curriculum context.

        Example: ``"Primary P5 Mathematics — Syllabus"``
        """
        parts: list[str] = []
        if self.education_level != EducationLevelHint.UNKNOWN:
            parts.append(self.education_level.value.replace("_", " ").title())
        if self.class_level != ClassLevel.UNKNOWN:
            parts.append(self.class_level.value.upper())
        if self.subject != SubjectHint.UNKNOWN:
            parts.append(self.subject.value.replace("_", " ").title())
        if self.document_type != DocumentType.UNKNOWN:
            parts.append(f"— {self.document_type.value.replace('_', ' ').title()}")
        return " ".join(parts) if parts else "Unknown curriculum context"


# ── Builder ────────────────────────────────────────────────────────────────────

class IntermediateDocumentBuilder:
    """
    Construct an ``IntermediateDocument`` from pipeline stage outputs.

    v2 adds ``with_curriculum_metadata()`` to wire in the results from
    ``CurriculumMetadataDetector``.  Existing call-sites that omit this
    step continue to work — the new fields simply carry their UNKNOWN defaults.

    Usage::

        builder = IntermediateDocumentBuilder()
        doc = (
            builder
            .with_source_metadata(raw_doc, extraction_result)
            .with_cleaned_text(cleaned_text)
            .with_headings(detected_headings)
            .with_sections(detected_sections)
            .with_curriculum_metadata(curriculum_metadata)  # new in v2
            .build()
        )
    """

    def __init__(self) -> None:
        self._title: str = "Untitled Document"
        self._source: DocumentSourceMetadata | None = None
        self._cleaned_text: str = ""
        self._headings: list[DetectedHeading] = []
        self._sections: list[DetectedSection] = []
        self._curriculum_metadata: CurriculumMetadata | None = None

    def with_source_metadata(
        self,
        raw_doc: Any,
        extraction_result: Any,
    ) -> IntermediateDocumentBuilder:
        """Populate source metadata from a ``RawDocument`` and ``ExtractionResult``."""
        self._title = raw_doc.title or "Untitled Document"
        self._source = DocumentSourceMetadata(
            source_path=raw_doc.source_path,
            format=raw_doc.format,
            extraction_status=extraction_result.status,
            total_pages=raw_doc.total_pages,
            encoding=raw_doc.encoding,
            original_title=raw_doc.title,
            original_author=raw_doc.author,
            document_metadata=raw_doc.document_metadata,
            extraction_warnings=extraction_result.warnings,
        )
        return self

    def with_cleaned_text(self, cleaned_text: str) -> IntermediateDocumentBuilder:
        self._cleaned_text = cleaned_text
        return self

    def with_headings(
        self, headings: list[DetectedHeading]
    ) -> IntermediateDocumentBuilder:
        self._headings = headings
        return self

    def with_sections(
        self, sections: list[DetectedSection]
    ) -> IntermediateDocumentBuilder:
        self._sections = sections
        return self

    def with_title(self, title: str) -> IntermediateDocumentBuilder:
        self._title = title
        return self

    def with_curriculum_metadata(
        self, metadata: CurriculumMetadata
    ) -> IntermediateDocumentBuilder:
        """
        Attach curriculum metadata inferred by ``CurriculumMetadataDetector``.

        When called, the new curriculum-aware fields on ``IntermediateDocument``
        are populated from *metadata*.  If this method is not called, all
        curriculum fields default to their UNKNOWN variants.
        """
        self._curriculum_metadata = metadata
        return self

    def build(self) -> IntermediateDocument:
        """
        Build and return the ``IntermediateDocument``.

        Raises:
            RuntimeError: If source metadata has not been set.
        """
        if self._source is None:
            raise RuntimeError(
                "Cannot build IntermediateDocument without source metadata. "
                "Call with_source_metadata() first."
            )

        headings = [
            IntermediateHeading(
                text=h.text,
                level=h.level.value,
                line_number=h.line_number,
                detection_method=h.detection_method,
            )
            for h in self._headings
        ]

        sections = [
            IntermediateSection(
                heading=s.heading_text,
                section_type=s.section_type,
                body=s.body,
                start_line=s.start_line,
                end_line=s.end_line,
            )
            for s in self._sections
        ]

        # Unpack curriculum metadata into individual fields when available
        cm = self._curriculum_metadata
        return IntermediateDocument(
            title=self._title,
            source=self._source,
            headings=headings,
            sections=sections,
            cleaned_text=self._cleaned_text,
            # v2 curriculum fields
            detected_title=cm.detected_title if cm else "",
            education_level=cm.education_level if cm else EducationLevelHint.UNKNOWN,
            class_level=cm.class_level if cm else ClassLevel.UNKNOWN,
            subject=cm.subject if cm else SubjectHint.UNKNOWN,
            document_type=cm.document_type if cm else DocumentType.UNKNOWN,
            curriculum_metadata=cm,
        )
