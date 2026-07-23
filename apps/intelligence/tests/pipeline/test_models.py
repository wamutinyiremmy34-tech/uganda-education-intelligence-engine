"""
Unit tests for pipeline/models.py

Covers enum values, ExtractedPage auto char_count, RawDocument properties,
and ExtractionResult.is_successful.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.pipeline.models import (
    DocumentFormat,
    ExtractedPage,
    ExtractionResult,
    ExtractionStatus,
    HeadingLevel,
    RawDocument,
    SectionType,
)


class TestEnums:
    def test_document_format_values(self) -> None:
        assert DocumentFormat.PDF == "pdf"
        assert DocumentFormat.DOCX == "docx"
        assert DocumentFormat.TXT == "txt"
        assert DocumentFormat.UNKNOWN == "unknown"

    def test_section_type_values(self) -> None:
        assert SectionType.LEARNING_OUTCOMES == "learning_outcomes"
        assert SectionType.TOPIC == "topic"
        assert SectionType.ASSESSMENT == "assessment"
        assert SectionType.UNKNOWN == "unknown"

    def test_heading_level_values(self) -> None:
        assert HeadingLevel.H1 == "h1"
        assert HeadingLevel.H4 == "h4"
        assert HeadingLevel.BODY == "body"

    def test_extraction_status_values(self) -> None:
        assert ExtractionStatus.SUCCESS == "success"
        assert ExtractionStatus.PARTIAL == "partial"
        assert ExtractionStatus.FAILED == "failed"


class TestExtractedPage:
    def test_basic_construction(self) -> None:
        page = ExtractedPage(raw_text="Hello world", page_number=1)
        assert page.raw_text == "Hello world"
        assert page.page_number == 1
        assert page.has_content is True

    def test_char_count_auto_populated(self) -> None:
        page = ExtractedPage(raw_text="Hello", char_count=0)
        # char_count validator reads raw_text length when value is 0
        assert page.char_count == 5

    def test_char_count_explicit_overrides(self) -> None:
        page = ExtractedPage(raw_text="Hello", char_count=99)
        assert page.char_count == 99

    def test_page_number_none_for_non_paginated(self) -> None:
        page = ExtractedPage(raw_text="content", page_number=None)
        assert page.page_number is None

    def test_page_number_below_minimum_raises(self) -> None:
        with pytest.raises(ValidationError):
            ExtractedPage(raw_text="content", page_number=0)

    def test_has_content_false_for_blank(self) -> None:
        page = ExtractedPage(raw_text="   ", has_content=False)
        assert page.has_content is False

    def test_extraction_warnings_default_empty(self) -> None:
        page = ExtractedPage(raw_text="content")
        assert page.extraction_warnings == []

    def test_immutability(self) -> None:
        page = ExtractedPage(raw_text="test")
        with pytest.raises((ValidationError, TypeError)):
            page.raw_text = "changed"  # type: ignore[misc]


class TestRawDocument:
    def _make_page(self, text: str, page_num: int | None = None) -> ExtractedPage:
        return ExtractedPage(
            raw_text=text,
            page_number=page_num,
            has_content=bool(text.strip()),
        )

    def test_full_text_joins_pages_with_form_feed(self) -> None:
        doc = RawDocument(
            source_path="/tmp/test.pdf",
            format=DocumentFormat.PDF,
            pages=[
                self._make_page("Page one", 1),
                self._make_page("Page two", 2),
            ],
        )
        assert doc.full_text == "Page one\fPage two"

    def test_page_count_property(self) -> None:
        doc = RawDocument(
            source_path="/tmp/test.txt",
            format=DocumentFormat.TXT,
            pages=[self._make_page("content")],
        )
        assert doc.page_count == 1

    def test_content_pages_filters_blank(self) -> None:
        doc = RawDocument(
            source_path="/tmp/test.pdf",
            format=DocumentFormat.PDF,
            pages=[
                self._make_page("content", 1),
                ExtractedPage(raw_text="", page_number=2, has_content=False),
                self._make_page("more content", 3),
            ],
        )
        assert len(doc.content_pages) == 2

    def test_optional_fields_default_none(self) -> None:
        doc = RawDocument(source_path="/tmp/f.txt", format=DocumentFormat.TXT)
        assert doc.title is None
        assert doc.author is None
        assert doc.encoding is None

    def test_empty_pages_list_by_default(self) -> None:
        doc = RawDocument(source_path="/tmp/f.txt", format=DocumentFormat.TXT)
        assert doc.pages == []
        assert doc.page_count == 0


class TestExtractionResult:
    def test_is_successful_on_success(self) -> None:
        result = ExtractionResult(
            status=ExtractionStatus.SUCCESS,
            source_path="/tmp/f.txt",
        )
        assert result.is_successful is True

    def test_is_successful_on_partial(self) -> None:
        result = ExtractionResult(
            status=ExtractionStatus.PARTIAL,
            source_path="/tmp/f.txt",
        )
        assert result.is_successful is True

    def test_is_not_successful_on_failed(self) -> None:
        result = ExtractionResult(
            status=ExtractionStatus.FAILED,
            source_path="/tmp/f.txt",
            errors=["something went wrong"],
        )
        assert result.is_successful is False

    def test_document_none_on_failed(self) -> None:
        result = ExtractionResult(
            status=ExtractionStatus.FAILED,
            source_path="/tmp/f.txt",
        )
        assert result.document is None

    def test_errors_and_warnings_default_empty(self) -> None:
        result = ExtractionResult(
            status=ExtractionStatus.SUCCESS,
            source_path="/tmp/f.txt",
        )
        assert result.errors == []
        assert result.warnings == []
