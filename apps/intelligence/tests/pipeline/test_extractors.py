"""
Unit tests for pipeline extractors — TXT, PDF, DOCX, and BaseExtractor.

All tests use real temporary files created by conftest fixtures so the
extractors exercise actual I/O without requiring committed binary assets.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.pipeline.extractors import (
    DOCXExtractor,
    MarkdownExtractor,
    PDFExtractor,
    TextExtractor,
    extractor_for_path,
    get_extractor,
)
from app.pipeline.models import DocumentFormat, ExtractionStatus

# ═══════════════════════════════════════════════════════════════════════════════
# TextExtractor
# ═══════════════════════════════════════════════════════════════════════════════

class TestTextExtractor:
    def test_supported_format(self) -> None:
        assert TextExtractor().supported_format == DocumentFormat.TXT

    def test_extracts_utf8_file(self, txt_file: Path) -> None:
        result = TextExtractor().extract(txt_file)
        assert result.status == ExtractionStatus.SUCCESS
        assert result.document is not None
        assert result.document.encoding == "utf-8"
        assert len(result.document.pages) == 1
        page = result.document.pages[0]
        assert page.has_content is True
        assert "Fractions" in page.raw_text

    def test_title_derived_from_filename(self, txt_file: Path) -> None:
        result = TextExtractor().extract(txt_file)
        assert result.document is not None
        # "mathematics_p5.txt" → "Mathematics P5"
        assert "Mathematics" in result.document.title

    def test_page_number_is_none_for_txt(self, txt_file: Path) -> None:
        result = TextExtractor().extract(txt_file)
        assert result.document is not None
        assert result.document.pages[0].page_number is None

    def test_extracts_latin1_file(self, latin1_txt_file: Path) -> None:
        result = TextExtractor().extract(latin1_txt_file)
        assert result.is_successful
        assert result.document is not None
        assert result.document.encoding != "utf-8"
        # Content should be recovered
        assert result.document.pages[0].has_content is True

    def test_empty_file_returns_partial(self, empty_txt_file: Path) -> None:
        result = TextExtractor().extract(empty_txt_file)
        assert result.status == ExtractionStatus.PARTIAL
        assert result.document is not None
        assert result.document.pages[0].has_content is False

    def test_whitespace_only_returns_partial(self, whitespace_txt_file: Path) -> None:
        result = TextExtractor().extract(whitespace_txt_file)
        assert result.status == ExtractionStatus.PARTIAL

    def test_missing_file_returns_failed(self, missing_file: Path) -> None:
        result = TextExtractor().extract(missing_file)
        assert result.status == ExtractionStatus.FAILED
        assert len(result.errors) > 0
        assert "not found" in result.errors[0].lower()

    def test_never_raises(self, tmp_path: Path) -> None:
        """BaseExtractor.extract() must never raise regardless of input."""
        non_existent = tmp_path / "ghost.txt"
        result = TextExtractor().extract(non_existent)
        assert result.status == ExtractionStatus.FAILED


# ═══════════════════════════════════════════════════════════════════════════════
# PDFExtractor
# ═══════════════════════════════════════════════════════════════════════════════

class TestPDFExtractor:
    def test_supported_format(self) -> None:
        assert PDFExtractor().supported_format == DocumentFormat.PDF

    def test_extracts_valid_pdf(self, pdf_file: Path) -> None:
        result = PDFExtractor().extract(pdf_file)
        # Our minimal PDF may or may not yield text depending on pypdf version;
        # either SUCCESS or PARTIAL is acceptable — what matters is no FAILED
        assert result.status in (ExtractionStatus.SUCCESS, ExtractionStatus.PARTIAL)
        assert result.document is not None
        assert result.document.format == DocumentFormat.PDF

    def test_pdf_has_page_numbers(self, pdf_file: Path) -> None:
        result = PDFExtractor().extract(pdf_file)
        assert result.document is not None
        for page in result.document.pages:
            # Every page must have a 1-based integer page_number
            assert page.page_number is not None
            assert page.page_number >= 1

    def test_pdf_title_from_filename_when_no_metadata(self, pdf_file: Path) -> None:
        result = PDFExtractor().extract(pdf_file)
        assert result.document is not None
        assert result.document.title  # non-empty

    def test_missing_pdf_returns_failed(self, missing_file: Path) -> None:
        bad_path = missing_file.with_suffix(".pdf")
        result = PDFExtractor().extract(bad_path)
        assert result.status == ExtractionStatus.FAILED

    def test_corrupt_file_returns_failed(self, tmp_path: Path) -> None:
        corrupt = tmp_path / "corrupt.pdf"
        corrupt.write_bytes(b"this is not a pdf at all %%%")
        result = PDFExtractor().extract(corrupt)
        assert result.status == ExtractionStatus.FAILED
        assert len(result.errors) > 0


# ═══════════════════════════════════════════════════════════════════════════════
# DOCXExtractor
# ═══════════════════════════════════════════════════════════════════════════════

class TestDOCXExtractor:
    def test_supported_format(self) -> None:
        assert DOCXExtractor().supported_format == DocumentFormat.DOCX

    def test_extracts_valid_docx(self, docx_file: Path) -> None:
        result = DOCXExtractor().extract(docx_file)
        assert result.status == ExtractionStatus.SUCCESS
        assert result.document is not None
        assert result.document.format == DocumentFormat.DOCX

    def test_docx_single_page_no_page_number(self, docx_file: Path) -> None:
        result = DOCXExtractor().extract(docx_file)
        assert result.document is not None
        assert len(result.document.pages) == 1
        assert result.document.pages[0].page_number is None

    def test_docx_heading_markers_present(self, docx_file: Path) -> None:
        result = DOCXExtractor().extract(docx_file)
        assert result.document is not None
        text = result.document.pages[0].raw_text
        # DOCX extractor emits [H1], [H2] markers
        assert "[H1]" in text or "[H2]" in text

    def test_docx_title_from_core_properties(self, docx_file: Path) -> None:
        result = DOCXExtractor().extract(docx_file)
        assert result.document is not None
        assert result.document.title == "Mathematics Primary Five"

    def test_docx_author_from_core_properties(self, docx_file: Path) -> None:
        result = DOCXExtractor().extract(docx_file)
        assert result.document is not None
        assert result.document.author == "NCDC Uganda"

    def test_docx_content_contains_headings(self, docx_file: Path) -> None:
        result = DOCXExtractor().extract(docx_file)
        assert result.document is not None
        text = result.document.pages[0].raw_text
        assert "Learning Outcomes" in text
        assert "Introduction" in text
        assert "Summary" in text

    def test_missing_docx_returns_failed(self, missing_file: Path) -> None:
        bad_path = missing_file.with_suffix(".docx")
        result = DOCXExtractor().extract(bad_path)
        assert result.status == ExtractionStatus.FAILED

    def test_corrupt_docx_returns_failed(self, tmp_path: Path) -> None:
        corrupt = tmp_path / "corrupt.docx"
        corrupt.write_bytes(b"not a real docx file at all")
        result = DOCXExtractor().extract(corrupt)
        assert result.status == ExtractionStatus.FAILED


# ═══════════════════════════════════════════════════════════════════════════════
# MarkdownExtractor
# ═══════════════════════════════════════════════════════════════════════════════

class TestMarkdownExtractor:
    def test_supported_format(self) -> None:
        assert MarkdownExtractor().supported_format == DocumentFormat.MARKDOWN

    def test_extracts_utf8_file(self, markdown_file: Path) -> None:
        result = MarkdownExtractor().extract(markdown_file)
        assert result.status == ExtractionStatus.SUCCESS
        assert result.document is not None
        assert result.document.format == DocumentFormat.MARKDOWN
        assert "Fractions" in result.document.pages[0].raw_text

    def test_page_number_is_none_for_markdown(self, markdown_file: Path) -> None:
        result = MarkdownExtractor().extract(markdown_file)
        assert result.document is not None
        assert result.document.pages[0].page_number is None


# ═══════════════════════════════════════════════════════════════════════════════
# Extractor registry helpers
# ═══════════════════════════════════════════════════════════════════════════════

class TestExtractorRegistry:
    def test_get_extractor_pdf(self) -> None:
        extractor = get_extractor(DocumentFormat.PDF)
        assert isinstance(extractor, PDFExtractor)

    def test_get_extractor_docx(self) -> None:
        extractor = get_extractor(DocumentFormat.DOCX)
        assert isinstance(extractor, DOCXExtractor)

    def test_get_extractor_txt(self) -> None:
        extractor = get_extractor(DocumentFormat.TXT)
        assert isinstance(extractor, TextExtractor)

    def test_get_extractor_markdown(self) -> None:
        extractor = get_extractor(DocumentFormat.MARKDOWN)
        assert isinstance(extractor, MarkdownExtractor)

    def test_get_extractor_unknown_raises(self) -> None:
        with pytest.raises(ValueError, match="No extractor"):
            get_extractor(DocumentFormat.UNKNOWN)

    def test_extractor_for_path_txt(self, txt_file: Path) -> None:
        extractor = extractor_for_path(txt_file)
        assert isinstance(extractor, TextExtractor)

    def test_extractor_for_path_pdf(self, pdf_file: Path) -> None:
        extractor = extractor_for_path(pdf_file)
        assert isinstance(extractor, PDFExtractor)

    def test_extractor_for_path_docx(self, docx_file: Path) -> None:
        extractor = extractor_for_path(docx_file)
        assert isinstance(extractor, DOCXExtractor)

    def test_extractor_for_path_unknown_raises(self, tmp_path: Path) -> None:
        unknown = tmp_path / "file.xyz"
        with pytest.raises(ValueError):
            extractor_for_path(unknown)

    @pytest.mark.parametrize("suffix,expected_cls", [
        (".txt", TextExtractor),
        (".pdf", PDFExtractor),
        (".docx", DOCXExtractor),
        (".md", MarkdownExtractor),
    ])
    def test_extractor_for_path_parametrised(
        self, tmp_path: Path, suffix: str, expected_cls: type
    ) -> None:
        f = tmp_path / f"file{suffix}"
        f.write_text("content")
        assert isinstance(extractor_for_path(f), expected_cls)
