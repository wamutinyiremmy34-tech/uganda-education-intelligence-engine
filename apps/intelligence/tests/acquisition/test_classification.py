"""Tests for FilenameDocumentClassifier."""

from __future__ import annotations

from app.acquisition.classification.classifier import FilenameDocumentClassifier
from app.acquisition.models.models import UploadedDocument
from app.pipeline.models import DocumentFormat, DocumentType


def _upload(filename: str) -> UploadedDocument:
    return UploadedDocument(original_filename=filename, stored_path=f"/tmp/{filename}", checksum="x", size_bytes=1)


class TestFilenameDocumentClassifier:
    def test_detects_format_from_extension(self) -> None:
        result = FilenameDocumentClassifier().classify(_upload("notes.pdf"))
        assert result.detected_format == DocumentFormat.PDF

    def test_unknown_extension_yields_unknown_format(self) -> None:
        result = FilenameDocumentClassifier().classify(_upload("notes.xyz"))
        assert result.detected_format == DocumentFormat.UNKNOWN

    def test_syllabus_keyword_in_filename_is_detected(self) -> None:
        result = FilenameDocumentClassifier().classify(_upload("mathematics_p5_syllabus.txt"))
        assert result.filename_hint_document_type == DocumentType.SYLLABUS

    def test_past_paper_keyword_is_detected(self) -> None:
        result = FilenameDocumentClassifier().classify(_upload("2023_past_paper.pdf"))
        assert result.filename_hint_document_type == DocumentType.PAST_PAPER

    def test_no_keyword_match_yields_unknown_document_type(self) -> None:
        result = FilenameDocumentClassifier().classify(_upload("document123.txt"))
        assert result.filename_hint_document_type == DocumentType.UNKNOWN

    def test_is_case_insensitive(self) -> None:
        result = FilenameDocumentClassifier().classify(_upload("SYLLABUS_Math.TXT"))
        assert result.detected_format == DocumentFormat.TXT
        assert result.filename_hint_document_type == DocumentType.SYLLABUS
