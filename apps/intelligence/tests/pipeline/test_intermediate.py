"""
Unit tests for transformers/intermediate.py

Covers IntermediateSection, IntermediateDocument, and
IntermediateDocumentBuilder construction from real pipeline outputs.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.pipeline.cleaners.text_cleaner import TextCleaner
from app.pipeline.detectors.headings import HeadingDetector
from app.pipeline.detectors.sections import SectionDetector
from app.pipeline.models import (
    DocumentFormat,
    ExtractedPage,
    ExtractionStatus,
    RawDocument,
    SectionType,
)
from app.pipeline.transformers.intermediate import (
    DocumentSourceMetadata,
    IntermediateDocument,
    IntermediateDocumentBuilder,
    IntermediateSection,
)

# ── Helpers ────────────────────────────────────────────────────────────────────

def _make_raw_doc(text: str, title: str = "Test Doc") -> RawDocument:
    page = ExtractedPage(raw_text=text, has_content=bool(text.strip()))
    return RawDocument(
        source_path="/tmp/test.txt",
        format=DocumentFormat.TXT,
        title=title,
        pages=[page],
    )


def _make_extraction_result(raw_doc: RawDocument):
    from app.pipeline.models import ExtractionResult
    return ExtractionResult(
        status=ExtractionStatus.SUCCESS,
        document=raw_doc,
        source_path=raw_doc.source_path,
    )


def _build_doc(text: str, title: str = "Test Document") -> IntermediateDocument:
    raw_doc = _make_raw_doc(text, title)
    extraction_result = _make_extraction_result(raw_doc)
    cleaned = TextCleaner().clean_page(text)
    headings = HeadingDetector().detect(cleaned)
    sections = SectionDetector().detect(cleaned, headings)
    return (
        IntermediateDocumentBuilder()
        .with_source_metadata(raw_doc, extraction_result)
        .with_cleaned_text(cleaned)
        .with_headings(headings)
        .with_sections(sections)
        .build()
    )


# ═══════════════════════════════════════════════════════════════════════════════
# IntermediateSection
# ═══════════════════════════════════════════════════════════════════════════════

class TestIntermediateSection:
    def test_word_count_auto_populated(self) -> None:
        section = IntermediateSection(
            section_type=SectionType.CONTENT,
            body="This is a five word sentence.",
        )
        assert section.word_count > 0

    def test_word_count_zero_for_empty_body(self) -> None:
        section = IntermediateSection(
            section_type=SectionType.CONTENT,
            body="",
        )
        assert section.word_count == 0

    def test_heading_none_for_preamble(self) -> None:
        section = IntermediateSection(
            section_type=SectionType.CONTENT,
            body="Preamble text.",
            heading=None,
        )
        assert section.heading is None

    def test_immutability(self) -> None:
        section = IntermediateSection(
            section_type=SectionType.SUMMARY,
            body="Some body text.",
        )
        with pytest.raises((ValidationError, TypeError)):
            section.body = "changed"  # type: ignore[misc]


# ═══════════════════════════════════════════════════════════════════════════════
# DocumentSourceMetadata
# ═══════════════════════════════════════════════════════════════════════════════

class TestDocumentSourceMetadata:
    def test_required_fields(self) -> None:
        meta = DocumentSourceMetadata(
            source_path="/tmp/doc.txt",
            format=DocumentFormat.TXT,
            extraction_status=ExtractionStatus.SUCCESS,
        )
        assert meta.source_path == "/tmp/doc.txt"
        assert meta.format == DocumentFormat.TXT

    def test_processed_at_auto_populated(self) -> None:
        meta = DocumentSourceMetadata(
            source_path="/tmp/doc.txt",
            format=DocumentFormat.TXT,
            extraction_status=ExtractionStatus.SUCCESS,
        )
        assert meta.processed_at is not None

    def test_optional_fields_default_none(self) -> None:
        meta = DocumentSourceMetadata(
            source_path="/tmp/doc.txt",
            format=DocumentFormat.TXT,
            extraction_status=ExtractionStatus.SUCCESS,
        )
        assert meta.encoding is None
        assert meta.original_author is None


# ═══════════════════════════════════════════════════════════════════════════════
# IntermediateDocumentBuilder
# ═══════════════════════════════════════════════════════════════════════════════

class TestIntermediateDocumentBuilder:
    def test_build_without_source_metadata_raises(self) -> None:
        with pytest.raises(RuntimeError, match="source metadata"):
            IntermediateDocumentBuilder().build()

    def test_build_produces_intermediate_document(
        self, curriculum_text: str
    ) -> None:
        doc = _build_doc(curriculum_text, "Mathematics P5")
        assert isinstance(doc, IntermediateDocument)

    def test_title_set_from_raw_doc(self) -> None:
        doc = _build_doc("Some content text here.", title="My Title")
        assert doc.title == "My Title"

    def test_with_title_overrides_raw_doc_title(self) -> None:
        raw_doc = _make_raw_doc("Content", title="Original")
        er = _make_extraction_result(raw_doc)
        doc = (
            IntermediateDocumentBuilder()
            .with_source_metadata(raw_doc, er)
            .with_cleaned_text("Content")
            .with_title("Override Title")
            .build()
        )
        assert doc.title == "Override Title"

    def test_source_metadata_populated(self, curriculum_text: str) -> None:
        doc = _build_doc(curriculum_text)
        assert doc.source.source_path == "/tmp/test.txt"
        assert doc.source.format == DocumentFormat.TXT
        assert doc.source.extraction_status == ExtractionStatus.SUCCESS

    def test_cleaned_text_stored(self, curriculum_text: str) -> None:
        doc = _build_doc(curriculum_text)
        assert len(doc.cleaned_text) > 0

    def test_headings_populated(self, curriculum_text: str) -> None:
        doc = _build_doc(curriculum_text)
        assert doc.heading_count > 0

    def test_sections_populated(self, curriculum_text: str) -> None:
        doc = _build_doc(curriculum_text)
        assert doc.section_count > 0

    def test_fluent_builder_chaining(self) -> None:
        raw_doc = _make_raw_doc("Hello world content.", "Chain Test")
        er = _make_extraction_result(raw_doc)
        builder = IntermediateDocumentBuilder()
        result = (
            builder
            .with_source_metadata(raw_doc, er)
            .with_cleaned_text("Hello world content.")
            .with_headings([])
            .with_sections([])
            .build()
        )
        assert result.title == "Chain Test"


# ═══════════════════════════════════════════════════════════════════════════════
# IntermediateDocument properties
# ═══════════════════════════════════════════════════════════════════════════════

class TestIntermediateDocument:
    def test_section_count_property(self, curriculum_text: str) -> None:
        doc = _build_doc(curriculum_text)
        assert doc.section_count == len(doc.sections)

    def test_heading_count_property(self, curriculum_text: str) -> None:
        doc = _build_doc(curriculum_text)
        assert doc.heading_count == len(doc.headings)

    def test_word_count_property(self, curriculum_text: str) -> None:
        doc = _build_doc(curriculum_text)
        expected = len(doc.cleaned_text.split())
        assert doc.word_count == expected

    def test_get_sections_by_type(self, curriculum_text: str) -> None:
        doc = _build_doc(curriculum_text)
        summaries = doc.get_sections(SectionType.SUMMARY)
        assert all(s.section_type == SectionType.SUMMARY for s in summaries)

    def test_has_section_true_when_present(self, curriculum_text: str) -> None:
        doc = _build_doc(curriculum_text)
        assert doc.has_section(SectionType.SUMMARY)

    def test_has_section_false_when_absent(self) -> None:
        doc = _build_doc("Simple text without any headings or structure.")
        # REFERENCES section very unlikely in this text
        assert not doc.has_section(SectionType.REFERENCES)

    def test_sections_by_type_groups_correctly(self, curriculum_text: str) -> None:
        doc = _build_doc(curriculum_text)
        grouped = doc.sections_by_type
        for section_type, sections in grouped.items():
            assert all(s.section_type == section_type for s in sections)

    def test_pipeline_version_default(self, curriculum_text: str) -> None:
        doc = _build_doc(curriculum_text)
        assert doc.pipeline_version == "1.0.0"

    def test_document_immutable(self, curriculum_text: str) -> None:
        doc = _build_doc(curriculum_text)
        with pytest.raises((ValidationError, TypeError)):
            doc.title = "Changed"  # type: ignore[misc]

    def test_heading_level_stored_as_string(self, curriculum_text: str) -> None:
        doc = _build_doc(curriculum_text)
        for h in doc.headings:
            assert isinstance(h.level, str)
