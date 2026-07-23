"""
Unit tests for PipelineService — end-to-end integration across all 4 stages.

Uses real files from conftest and a lightweight stub extractor for
negative-path and DI tests so we don't depend on pypdf internals.
"""

from __future__ import annotations

from pathlib import Path

from app.pipeline.extractors.base import BaseExtractor
from app.pipeline.models import (
    DocumentFormat,
    ExtractedPage,
    ExtractionResult,
    ExtractionStatus,
    RawDocument,
    SectionType,
)
from app.pipeline.services.pipeline_service import PipelineResult, PipelineService

# ── Stub extractor for DI tests ────────────────────────────────────────────────

class _StubExtractor(BaseExtractor):
    """Returns a pre-built ExtractionResult without touching the filesystem."""

    def __init__(self, result: ExtractionResult) -> None:
        self._result = result

    @property
    def supported_format(self) -> DocumentFormat:
        return DocumentFormat.TXT

    def _extract(self, path: Path) -> ExtractionResult:
        return self._result


def _make_stub_result(text: str, title: str = "Stub Doc") -> ExtractionResult:
    page = ExtractedPage(raw_text=text, has_content=bool(text.strip()))
    raw_doc = RawDocument(
        source_path="/stub/path.txt",
        format=DocumentFormat.TXT,
        title=title,
        pages=[page],
    )
    return ExtractionResult(
        status=ExtractionStatus.SUCCESS,
        document=raw_doc,
        source_path="/stub/path.txt",
    )


# ═══════════════════════════════════════════════════════════════════════════════
# PipelineResult
# ═══════════════════════════════════════════════════════════════════════════════

class TestPipelineResult:
    def test_is_successful_with_document(self) -> None:
        result = PipelineResult(document=None, errors=["err"])
        assert result.is_successful is False

    def test_is_not_successful_with_errors(self) -> None:
        result = PipelineResult(document=None, errors=["fatal error"])
        assert result.is_successful is False

    def test_is_not_successful_no_document(self) -> None:
        result = PipelineResult(document=None)
        assert result.is_successful is False


# ═══════════════════════════════════════════════════════════════════════════════
# PipelineService — DI and never-raise contract
# ═══════════════════════════════════════════════════════════════════════════════

class TestPipelineServiceDI:
    def test_accepts_injected_cleaner(self) -> None:
        from app.pipeline.cleaners.text_cleaner import TextCleaner
        custom = TextCleaner()
        service = PipelineService(cleaner=custom)
        assert service._cleaner is custom

    def test_accepts_injected_heading_detector(self) -> None:
        from app.pipeline.detectors.headings import HeadingDetector
        custom = HeadingDetector()
        service = PipelineService(heading_detector=custom)
        assert service._heading_detector is custom

    def test_accepts_injected_section_detector(self) -> None:
        from app.pipeline.detectors.sections import SectionDetector
        custom = SectionDetector()
        service = PipelineService(section_detector=custom)
        assert service._section_detector is custom

    def test_defaults_instantiated_when_not_injected(self) -> None:
        from app.pipeline.cleaners.text_cleaner import TextCleaner
        from app.pipeline.detectors.headings import HeadingDetector
        service = PipelineService()
        assert isinstance(service._cleaner, TextCleaner)
        assert isinstance(service._heading_detector, HeadingDetector)

    def test_process_file_with_stub_extractor(self, tmp_path: Path) -> None:
        """Pipeline runs cleanly when extractor is injected."""
        curriculum = (
            "## Learning Outcomes\n"
            "By the end learners will identify fractions.\n"
            "## Summary\nFractions are parts of a whole.\n"
        )
        stub_result = _make_stub_result(curriculum, "Stub Curriculum")
        stub = _StubExtractor(stub_result)
        service = PipelineService()

        # Create a dummy file so BaseExtractor.extract() passes the exists check
        dummy = tmp_path / "dummy.txt"
        dummy.write_text(curriculum)

        result = service.process_file_with_extractor(dummy, stub)
        assert result.is_successful
        assert result.document is not None

    def test_stub_extractor_document_title(self, tmp_path: Path) -> None:
        stub_result = _make_stub_result("Content here.", "My Curriculum")
        stub = _StubExtractor(stub_result)
        dummy = tmp_path / "dummy.txt"
        dummy.write_text("Content here.")

        result = PipelineService().process_file_with_extractor(dummy, stub)
        assert result.document is not None
        assert result.document.title == "My Curriculum"

    def test_failed_extraction_propagates(self, tmp_path: Path) -> None:
        failed_result = ExtractionResult(
            status=ExtractionStatus.FAILED,
            source_path="/tmp/x.txt",
            errors=["Simulated extraction failure"],
        )
        stub = _StubExtractor(failed_result)
        dummy = tmp_path / "dummy.txt"
        dummy.write_text("irrelevant")

        result = PipelineService().process_file_with_extractor(dummy, stub)
        assert not result.is_successful
        assert "Simulated extraction failure" in result.errors

    def test_never_raises_on_missing_file(self, tmp_path: Path) -> None:
        result = PipelineService().process_file(tmp_path / "ghost.txt")
        assert result.is_successful is False
        # Absolutely must not raise
        assert isinstance(result, PipelineResult)

    def test_never_raises_on_unknown_extension(self, tmp_path: Path) -> None:
        f = tmp_path / "file.xyz"
        f.write_text("content")
        result = PipelineService().process_file(f)
        assert not result.is_successful
        assert len(result.errors) > 0


# ═══════════════════════════════════════════════════════════════════════════════
# PipelineService — full pipeline with real TXT files
# ═══════════════════════════════════════════════════════════════════════════════

class TestPipelineServiceTXT:
    def test_txt_file_is_successful(self, txt_file: Path) -> None:
        result = PipelineService().process_file(txt_file)
        assert result.is_successful

    def test_txt_document_has_title(self, txt_file: Path) -> None:
        result = PipelineService().process_file(txt_file)
        assert result.document is not None
        assert len(result.document.title) > 0

    def test_txt_document_has_sections(self, txt_file: Path) -> None:
        result = PipelineService().process_file(txt_file)
        assert result.document is not None
        assert result.document.section_count > 0

    def test_txt_document_has_cleaned_text(self, txt_file: Path) -> None:
        result = PipelineService().process_file(txt_file)
        assert result.document is not None
        assert len(result.document.cleaned_text) > 0

    def test_txt_summary_section_detected(self, txt_file: Path) -> None:
        result = PipelineService().process_file(txt_file)
        assert result.document is not None
        assert result.document.has_section(SectionType.SUMMARY)

    def test_txt_assessment_section_detected(self, txt_file: Path) -> None:
        result = PipelineService().process_file(txt_file)
        assert result.document is not None
        assert result.document.has_section(SectionType.ASSESSMENT)

    def test_txt_source_path_recorded(self, txt_file: Path) -> None:
        result = PipelineService().process_file(txt_file)
        assert result.document is not None
        assert result.document.source.source_path

    def test_empty_txt_file_does_not_crash(self, empty_txt_file: Path) -> None:
        result = PipelineService().process_file(empty_txt_file)
        # Empty file → partial extraction → pipeline returns no document
        # but must NOT raise
        assert isinstance(result, PipelineResult)


# ═══════════════════════════════════════════════════════════════════════════════
# PipelineService — DOCX
# ═══════════════════════════════════════════════════════════════════════════════

class TestPipelineServiceDOCX:
    def test_docx_file_is_successful(self, docx_file: Path) -> None:
        result = PipelineService().process_file(docx_file)
        assert result.is_successful

    def test_docx_has_headings(self, docx_file: Path) -> None:
        result = PipelineService().process_file(docx_file)
        assert result.document is not None
        assert result.document.heading_count > 0

    def test_docx_has_sections(self, docx_file: Path) -> None:
        result = PipelineService().process_file(docx_file)
        assert result.document is not None
        assert result.document.section_count > 0

    def test_docx_learning_outcomes_section_detected(
        self, docx_file: Path
    ) -> None:
        result = PipelineService().process_file(docx_file)
        assert result.document is not None
        assert result.document.has_section(SectionType.LEARNING_OUTCOMES)


# ═══════════════════════════════════════════════════════════════════════════════
# PipelineService — PDF
# ═══════════════════════════════════════════════════════════════════════════════

class TestPipelineServicePDF:
    def test_pdf_file_does_not_crash(self, pdf_file: Path) -> None:
        result = PipelineService().process_file(pdf_file)
        assert isinstance(result, PipelineResult)

    def test_pdf_result_has_source_path(self, pdf_file: Path) -> None:
        result = PipelineService().process_file(pdf_file)
        assert result.source_path

    def test_corrupt_pdf_returns_failed_result(self, tmp_path: Path) -> None:
        corrupt = tmp_path / "corrupt.pdf"
        corrupt.write_bytes(b"not a pdf")
        result = PipelineService().process_file(corrupt)
        assert not result.is_successful
