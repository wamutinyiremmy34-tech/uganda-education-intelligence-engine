"""
Pipeline domain models — Pydantic v2.

These models represent the data that flows through each stage of the
Curriculum Intelligence Pipeline:

  File on disk
    ↓  ExtractorResult
  RawDocument  (one page per entry)
    ↓  TextCleaner
  CleanedDocument
    ↓  Detectors
  DetectedHeading / DetectedSection
    ↓  IntermediateDocumentBuilder
  IntermediateDocument  → (future) CKO generation
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field, field_validator

# ── Enumerations ───────────────────────────────────────────────────────────────


class DocumentFormat(StrEnum):
    """Supported input document formats."""

    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"
    MARKDOWN = "md"
    UNKNOWN = "unknown"


class SectionType(StrEnum):
    """
    Curriculum section types detectable within a document.

    Aligned to common Ugandan NCDC document structures.
    """

    TOPIC = "topic"
    SUB_TOPIC = "sub_topic"
    LEARNING_OUTCOMES = "learning_outcomes"
    OBJECTIVES = "objectives"
    ACTIVITIES = "activities"
    EXAMPLES = "examples"
    EXERCISES = "exercises"
    ASSESSMENT = "assessment"
    SUMMARY = "summary"
    REFERENCES = "references"
    INTRODUCTION = "introduction"
    CONTENT = "content"
    UNKNOWN = "unknown"


class HeadingLevel(StrEnum):
    """Visual / structural heading hierarchy."""

    H1 = "h1"   # Title / chapter
    H2 = "h2"   # Section
    H3 = "h3"   # Sub-section
    H4 = "h4"   # Minor heading
    BODY = "body"


class ExtractionStatus(StrEnum):
    """Outcome of a document extraction attempt."""

    SUCCESS = "success"
    PARTIAL = "partial"    # extracted with warnings (e.g. some pages blank)
    FAILED = "failed"


class EducationLevelHint(StrEnum):
    """
    Ugandan education level inferred from document content.

    Values mirror ``app.knowledge.schemas.enums.EducationLevel`` but live
    here so the pipeline has no dependency on the knowledge layer.
    """

    NURSERY = "nursery"
    PRIMARY = "primary"           # P1 – P7
    LOWER_SECONDARY = "lower_secondary"    # S1 – S4  (O-Level)
    UPPER_SECONDARY = "upper_secondary"    # S5 – S6  (A-Level)
    TERTIARY = "tertiary"
    VOCATIONAL = "vocational"
    UNKNOWN = "unknown"


class SubjectHint(StrEnum):
    """Subject area inferred from document content."""

    MATHEMATICS = "mathematics"
    ENGLISH = "english"
    SCIENCE = "science"
    SOCIAL_STUDIES = "social_studies"
    ICT = "ict"
    KISWAHILI = "kiswahili"
    RELIGIOUS_EDUCATION = "religious_education"
    PHYSICAL_EDUCATION = "physical_education"
    AGRICULTURE = "agriculture"
    HISTORY = "history"
    GEOGRAPHY = "geography"
    BIOLOGY = "biology"
    CHEMISTRY = "chemistry"
    PHYSICS = "physics"
    COMMERCE = "commerce"
    HOME_ECONOMICS = "home_economics"
    ARTS_AND_CRAFTS = "arts_and_crafts"
    MUSIC = "music"
    UNKNOWN = "unknown"


class DocumentType(StrEnum):
    """
    High-level classification of the document's purpose.

    Helps downstream CKO generation choose the right extraction strategy.
    """

    SYLLABUS = "syllabus"           # full curriculum syllabus
    SCHEME_OF_WORK = "scheme_of_work"
    LESSON_PLAN = "lesson_plan"
    TEXTBOOK = "textbook"
    PAST_PAPER = "past_paper"       # exam / past paper
    MARKING_SCHEME = "marking_scheme"
    STUDY_GUIDE = "study_guide"
    RESOURCE_SHEET = "resource_sheet"
    UNKNOWN = "unknown"


class ClassLevel(StrEnum):
    """
    Specific class / grade within an education level, as used in Uganda.

    Primary: P1–P7.  Lower secondary: S1–S4.  Upper secondary: S5–S6.
    """

    P1 = "p1"
    P2 = "p2"
    P3 = "p3"
    P4 = "p4"
    P5 = "p5"
    P6 = "p6"
    P7 = "p7"
    S1 = "s1"
    S2 = "s2"
    S3 = "s3"
    S4 = "s4"
    S5 = "s5"
    S6 = "s6"
    UNKNOWN = "unknown"


# ── Raw extraction models ──────────────────────────────────────────────────────


class ExtractedPage(BaseModel):
    """
    Raw text and metadata for one page (or logical block) of a document.

    ``page_number`` is 1-based and ``None`` for formats that have no concept
    of pages (e.g. plain-text files).
    """

    model_config = {"frozen": True}

    page_number: int | None = Field(
        default=None,
        ge=1,
        description="1-based page number; None for non-paginated formats.",
    )
    raw_text: str = Field(
        ...,
        description="Verbatim text extracted from this page before any cleaning.",
    )
    char_count: int = Field(
        default=0,
        ge=0,
        description="Character count of raw_text for quick size checks.",
    )
    has_content: bool = Field(
        default=True,
        description="False for pages that appear blank or contain only whitespace.",
    )
    extraction_warnings: list[str] = Field(
        default_factory=list,
        description="Non-fatal extraction warnings for this page.",
    )

    @field_validator("char_count", mode="before")
    @classmethod
    def _auto_char_count(cls, v: Any, info: Any) -> int:
        """Auto-populate char_count from raw_text if not supplied."""
        if v == 0 and "raw_text" in (info.data or {}):
            return len(info.data["raw_text"])
        return int(v)


class RawDocument(BaseModel):
    """
    The complete raw extraction result for a single source document.

    Produced by an extractor and consumed by the cleaning stage.
    """

    model_config = {"frozen": True}

    source_path: str = Field(
        ...,
        description="Absolute or relative path to the source file.",
    )
    format: DocumentFormat = Field(
        ...,
        description="Detected or declared document format.",
    )
    title: str | None = Field(
        default=None,
        description="Document title extracted from metadata or filename.",
    )
    author: str | None = Field(
        default=None,
        description="Document author from metadata, if available.",
    )
    total_pages: int = Field(
        default=0,
        ge=0,
        description="Total page count; 0 for non-paginated formats.",
    )
    pages: list[ExtractedPage] = Field(
        default_factory=list,
        description="Ordered list of extracted pages.",
    )
    document_metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Raw metadata dict from the source (PDF XMP, DOCX core props, etc.).",
    )
    encoding: str | None = Field(
        default=None,
        description="Character encoding detected for text files.",
    )

    @property
    def full_text(self) -> str:
        """Concatenate all page texts with a form-feed separator."""
        return "\f".join(p.raw_text for p in self.pages)

    @property
    def page_count(self) -> int:
        return len(self.pages)

    @property
    def content_pages(self) -> list[ExtractedPage]:
        """Return pages that contain actual content (non-blank)."""
        return [p for p in self.pages if p.has_content]


class ExtractionResult(BaseModel):
    """
    The outcome of running an extractor against a single file.

    Wraps ``RawDocument`` with status and error information so the pipeline
    can handle failures gracefully without raising.
    """

    model_config = {"frozen": True}

    status: ExtractionStatus = Field(...)
    document: RawDocument | None = Field(
        default=None,
        description="Populated on SUCCESS or PARTIAL; None on FAILED.",
    )
    errors: list[str] = Field(
        default_factory=list,
        description="Fatal errors that caused FAILED status.",
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Non-fatal warnings accumulated during extraction.",
    )
    source_path: str = Field(
        ...,
        description="Path to the file that was processed.",
    )

    @property
    def is_successful(self) -> bool:
        return self.status in (ExtractionStatus.SUCCESS, ExtractionStatus.PARTIAL)
