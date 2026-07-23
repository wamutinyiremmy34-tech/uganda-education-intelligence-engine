"""
PipelineService — orchestrates the full document processing pipeline.

Stage order
-----------
1. Extraction   — format-specific extractor produces ``ExtractionResult``
2. Cleaning     — ``TextCleaner`` normalises each page's text
3. Detection    — ``HeadingDetector`` + ``SectionDetector`` structure the text
4. Curriculum   — ``CurriculumMetadataDetector`` infers education level, class,
                   subject and document type   (NEW in v2)
5. Transform    — ``IntermediateDocumentBuilder`` assembles the final model

The service is injected with its dependencies at construction time (DI), making
it straightforward to test each stage independently.

Usage::

    service = PipelineService()
    result  = service.process_file(Path("syllabus.pdf"))
    if result.is_successful:
        doc = result.document
        print(doc.title)
        print(doc.curriculum_summary)        # "Primary P5 Mathematics — Syllabus"
        print(doc.education_level)           # EducationLevelHint.PRIMARY
        print(doc.subject)                   # SubjectHint.MATHEMATICS
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from app.pipeline.cleaners.text_cleaner import TextCleaner
from app.pipeline.detectors.curriculum import CurriculumMetadataDetector
from app.pipeline.detectors.headings import HeadingDetector
from app.pipeline.detectors.sections import SectionDetector
from app.pipeline.extractors import extractor_for_path
from app.pipeline.extractors.base import BaseExtractor
from app.pipeline.models import ExtractionStatus
from app.pipeline.transformers.intermediate import (
    IntermediateDocument,
    IntermediateDocumentBuilder,
)

# ── Result wrapper ─────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class PipelineResult:
    """
    Outcome of a full pipeline run for a single document.

    ``document`` is populated only when processing succeeds or partially
    succeeds (some pages were unreadable but at least one had content).
    ``errors`` contains fatal messages; ``warnings`` contains non-fatal ones.
    """

    document: IntermediateDocument | None
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    source_path: str = ""

    @property
    def is_successful(self) -> bool:
        return self.document is not None and not self.errors


# ── Service ────────────────────────────────────────────────────────────────────

class PipelineService:
    """
    End-to-end document processing pipeline.

    All dependencies are injected — pass custom implementations to
    override any stage (e.g. inject a mock extractor in tests).

    Args:
        cleaner:                ``TextCleaner`` instance.
        heading_detector:       ``HeadingDetector`` instance.
        section_detector:       ``SectionDetector`` instance.
        curriculum_detector:    ``CurriculumMetadataDetector`` instance (new in v2).
        pipeline_version:       Version string embedded in every ``IntermediateDocument``.
    """

    def __init__(
        self,
        cleaner: TextCleaner | None = None,
        heading_detector: HeadingDetector | None = None,
        section_detector: SectionDetector | None = None,
        curriculum_detector: CurriculumMetadataDetector | None = None,
        pipeline_version: str = "1.0.0",
    ) -> None:
        self._cleaner = cleaner or TextCleaner()
        self._heading_detector = heading_detector or HeadingDetector()
        self._section_detector = section_detector or SectionDetector()
        self._curriculum_detector = curriculum_detector or CurriculumMetadataDetector()
        self._pipeline_version = pipeline_version

    # ── Public API ─────────────────────────────────────────────────────────────

    def process_file(self, path: Path | str) -> PipelineResult:
        """
        Run the full pipeline against a single file.

        Args:
            path: Path to the document (PDF, DOCX, or TXT).

        Returns:
            A ``PipelineResult`` — never raises.
        """
        source_str = str(Path(path).resolve())

        try:
            extractor = extractor_for_path(path)
        except ValueError as exc:
            return PipelineResult(
                document=None,
                errors=[str(exc)],
                source_path=source_str,
            )

        return self._run(extractor, Path(path))

    def process_file_with_extractor(
        self,
        path: Path | str,
        extractor: BaseExtractor,
    ) -> PipelineResult:
        """
        Run the pipeline using an explicitly supplied extractor.

        Useful when the caller has already determined the format or wants
        to inject a custom/mock extractor.
        """
        return self._run(extractor, Path(path))

    # ── Internal orchestration ─────────────────────────────────────────────────

    def _run(self, extractor: BaseExtractor, path: Path) -> PipelineResult:
        """Execute all pipeline stages, capturing errors at each boundary."""
        source_str = str(path.resolve())
        all_warnings: list[str] = []

        # ── Stage 1: Extraction ────────────────────────────────────────────────
        extraction_result = extractor.extract(path)
        all_warnings.extend(extraction_result.warnings)

        if extraction_result.status == ExtractionStatus.FAILED:
            return PipelineResult(
                document=None,
                errors=extraction_result.errors,
                warnings=all_warnings,
                source_path=source_str,
            )

        raw_doc = extraction_result.document
        if raw_doc is None:
            return PipelineResult(
                document=None,
                errors=["Extractor returned no document despite non-FAILED status."],
                warnings=all_warnings,
                source_path=source_str,
            )

        # ── Stage 2: Cleaning ──────────────────────────────────────────────────
        try:
            cleaned_text = self._clean_document(raw_doc)
        except Exception as exc:  # noqa: BLE001
            return PipelineResult(
                document=None,
                errors=[f"Cleaning stage failed: {type(exc).__name__}: {exc}"],
                warnings=all_warnings,
                source_path=source_str,
            )

        # ── Stage 3: Section detection ─────────────────────────────────────────
        try:
            headings = self._heading_detector.detect(cleaned_text)
            sections = self._section_detector.detect(cleaned_text, headings)
        except Exception as exc:  # noqa: BLE001
            return PipelineResult(
                document=None,
                errors=[f"Detection stage failed: {type(exc).__name__}: {exc}"],
                warnings=all_warnings,
                source_path=source_str,
            )

        # ── Stage 4: Curriculum metadata detection (NEW in v2) ────────────────
        try:
            curriculum_metadata = self._curriculum_detector.detect(
                text=cleaned_text,
                document_title=raw_doc.title or "",
            )
        except Exception as exc:  # noqa: BLE001
            # Non-fatal: log a warning and continue with UNKNOWN metadata
            all_warnings.append(
                f"Curriculum detection failed (metadata will be UNKNOWN): "
                f"{type(exc).__name__}: {exc}"
            )
            from app.pipeline.detectors.curriculum import CurriculumMetadata
            curriculum_metadata = CurriculumMetadata()

        # ── Stage 5: Transform ─────────────────────────────────────────────────
        try:
            document = (
                IntermediateDocumentBuilder()
                .with_source_metadata(raw_doc, extraction_result)
                .with_cleaned_text(cleaned_text)
                .with_headings(headings)
                .with_sections(sections)
                .with_curriculum_metadata(curriculum_metadata)
                .build()
            )
        except Exception as exc:  # noqa: BLE001
            return PipelineResult(
                document=None,
                errors=[f"Transform stage failed: {type(exc).__name__}: {exc}"],
                warnings=all_warnings,
                source_path=source_str,
            )

        return PipelineResult(
            document=document,
            warnings=all_warnings,
            source_path=source_str,
        )

    def _clean_document(self, raw_doc: object) -> str:
        """
        Clean all pages and concatenate into a single string.

        Pages are separated by a double newline so the detector can treat
        the document as one continuous stream without cross-page artifacts.
        """
        page_texts: list[str] = []
        for page in raw_doc.pages:  # type: ignore[attr-defined]
            if page.has_content:
                result = self._cleaner.clean(page.raw_text)
                if result.cleaned_text.strip():
                    page_texts.append(result.cleaned_text)

        return "\n\n".join(page_texts)
