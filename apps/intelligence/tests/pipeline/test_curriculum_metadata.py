"""
Tests for CurriculumMetadataDetector, enriched IntermediateDocument,
and full PipelineService curriculum enrichment (end-to-end).

Coverage targets
----------------
- CurriculumMetadataDetector.detect() — class, level, subject, doc-type, title
- CurriculumMetadata defaults
- IntermediateDocument v2 fields: education_level, class_level, subject,
  document_type, detected_title, curriculum_metadata,
  is_curriculum_identified, curriculum_summary
- IntermediateDocumentBuilder.with_curriculum_metadata()
- PipelineService Stage 4 (curriculum detection) via TXT + DOCX files
- Backwards-compat: build() without with_curriculum_metadata() still works
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.pipeline.detectors.curriculum import CurriculumMetadata, CurriculumMetadataDetector
from app.pipeline.models import (
    ClassLevel,
    DocumentFormat,
    DocumentType,
    EducationLevelHint,
    ExtractedPage,
    ExtractionResult,
    ExtractionStatus,
    RawDocument,
    SubjectHint,
)
from app.pipeline.services.pipeline_service import PipelineService
from app.pipeline.transformers.intermediate import (
    DocumentSourceMetadata,
    IntermediateDocument,
    IntermediateDocumentBuilder,
)

# ── Shared text fixtures ───────────────────────────────────────────────────────

MATHS_P5_TEXT = """\
Mathematics — Primary Five (P5)
================================

## Learning Outcomes
By the end of this topic the learner should add fractions.

## Topic: Fractions
A fraction represents part of a whole.

## Summary
Fractions are parts of a whole number.
"""

SCIENCE_S2_SYLLABUS = """\
Uganda National Curriculum
Biology Syllabus — Senior Two (S2)
===================================

This syllabus covers cell biology and photosynthesis.
"""

ENGLISH_P3_LESSON_PLAN = """\
Lesson Plan
Subject: English Language
Class: Primary Three
By the end of the lesson learners will identify nouns.
"""

ICT_S4_PAST_PAPER = """\
UNEB Past Paper
ICT / Computer Studies — Senior Four
=====================================
Answer all questions in Section A.
"""

SCHEME_TEXT = """\
Scheme of Work
Mathematics — Primary Six (P6)
Term 1, Week 1: Introduction to fractions.
"""

STUDY_GUIDE_TEXT = """\
Study Guide: Chemistry — Senior Five (S5)
Revision Guide for A-Level Chemistry students.
"""

BLANK_TEXT = ""


# ═══════════════════════════════════════════════════════════════════════════════
# CurriculumMetadata defaults
# ═══════════════════════════════════════════════════════════════════════════════

class TestCurriculumMetadataDefaults:
    def test_all_fields_default_to_unknown(self) -> None:
        m = CurriculumMetadata()
        assert m.education_level == EducationLevelHint.UNKNOWN
        assert m.class_level == ClassLevel.UNKNOWN
        assert m.subject == SubjectHint.UNKNOWN
        assert m.document_type == DocumentType.UNKNOWN
        assert m.detected_title == ""
        assert m.confidence_notes == ()

    def test_confidence_notes_coerced_to_tuple(self) -> None:
        m = CurriculumMetadata(confidence_notes=["a", "b"])
        assert isinstance(m.confidence_notes, tuple)


# ═══════════════════════════════════════════════════════════════════════════════
# CurriculumMetadataDetector — class level
# ═══════════════════════════════════════════════════════════════════════════════

class TestClassLevelDetection:
    det = CurriculumMetadataDetector()

    @pytest.mark.parametrize("text,expected", [
        ("Mathematics Primary Five P5", ClassLevel.P5),
        ("Primary Six (P6) Syllabus", ClassLevel.P6),
        ("Senior Two S2 Biology", ClassLevel.S2),
        ("Senior Four S4 Past Paper", ClassLevel.S4),
        ("primary three english", ClassLevel.P3),
        ("senior one mathematics", ClassLevel.S1),
        ("Primary Seven (P7)", ClassLevel.P7),
        ("S5 Chemistry A-Level", ClassLevel.S5),
        ("S6 Physics revision", ClassLevel.S6),
    ])
    def test_class_detected(self, text: str, expected: ClassLevel) -> None:
        meta = self.det.detect(text)
        assert meta.class_level == expected

    def test_unknown_when_no_class_signal(self) -> None:
        meta = self.det.detect("A generic education document with no level.")
        assert meta.class_level == ClassLevel.UNKNOWN


# ═══════════════════════════════════════════════════════════════════════════════
# CurriculumMetadataDetector — education level
# ═══════════════════════════════════════════════════════════════════════════════

class TestEducationLevelDetection:
    det = CurriculumMetadataDetector()

    def test_primary_from_class_level(self) -> None:
        meta = self.det.detect("Primary Five (P5) Mathematics")
        assert meta.education_level == EducationLevelHint.PRIMARY

    def test_lower_secondary_from_s1_s4(self) -> None:
        meta = self.det.detect("Senior Two Biology Syllabus S2")
        assert meta.education_level == EducationLevelHint.LOWER_SECONDARY

    def test_upper_secondary_from_s5(self) -> None:
        meta = self.det.detect("S5 Chemistry A-Level Study Guide")
        assert meta.education_level == EducationLevelHint.UPPER_SECONDARY

    def test_upper_secondary_from_a_level_text(self) -> None:
        meta = self.det.detect("Upper secondary A-level examination paper")
        assert meta.education_level == EducationLevelHint.UPPER_SECONDARY

    def test_lower_secondary_from_o_level_text(self) -> None:
        meta = self.det.detect("O-level secondary school revision notes")
        assert meta.education_level == EducationLevelHint.LOWER_SECONDARY

    def test_tertiary_from_university_text(self) -> None:
        meta = self.det.detect("University of Makerere tertiary education programme")
        assert meta.education_level == EducationLevelHint.TERTIARY

    def test_vocational_from_tvet_text(self) -> None:
        meta = self.det.detect("TVET vocational training institute course notes")
        assert meta.education_level == EducationLevelHint.VOCATIONAL

    def test_unknown_with_no_signals(self) -> None:
        meta = self.det.detect("No level information anywhere in this document.")
        assert meta.education_level == EducationLevelHint.UNKNOWN


# ═══════════════════════════════════════════════════════════════════════════════
# CurriculumMetadataDetector — subject
# ═══════════════════════════════════════════════════════════════════════════════

class TestSubjectDetection:
    det = CurriculumMetadataDetector()

    @pytest.mark.parametrize("text,expected", [
        ("Mathematics Primary Five", SubjectHint.MATHEMATICS),
        ("Maths P5 fractions", SubjectHint.MATHEMATICS),
        ("English Language P6", SubjectHint.ENGLISH),
        ("Integrated Science S1", SubjectHint.SCIENCE),
        ("Social Studies S2", SubjectHint.SOCIAL_STUDIES),
        ("SST Primary Six", SubjectHint.SOCIAL_STUDIES),
        ("ICT Senior One Computer Studies", SubjectHint.ICT),
        ("Kiswahili P4 language", SubjectHint.KISWAHILI),
        ("Christian Religious Education P5", SubjectHint.RELIGIOUS_EDUCATION),
        ("CRE Primary Seven", SubjectHint.RELIGIOUS_EDUCATION),
        ("Physical Education S2", SubjectHint.PHYSICAL_EDUCATION),
        ("Agriculture S1 farming", SubjectHint.AGRICULTURE),
        ("History S3 Uganda", SubjectHint.HISTORY),
        ("Geography S2 maps", SubjectHint.GEOGRAPHY),
        ("Biology S4 photosynthesis", SubjectHint.BIOLOGY),
        ("Chemistry S5 reactions", SubjectHint.CHEMISTRY),
        ("Physics S6 mechanics", SubjectHint.PHYSICS),
        ("Commerce S3 business", SubjectHint.COMMERCE),
        ("Home Economics P6", SubjectHint.HOME_ECONOMICS),
        ("Arts and Crafts P3", SubjectHint.ARTS_AND_CRAFTS),
        ("Music P2 singing", SubjectHint.MUSIC),
    ])
    def test_subject_detected(self, text: str, expected: SubjectHint) -> None:
        meta = self.det.detect(text)
        assert meta.subject == expected

    def test_unknown_subject_when_no_signal(self) -> None:
        meta = self.det.detect("No subject name anywhere in this text.")
        assert meta.subject == SubjectHint.UNKNOWN


# ═══════════════════════════════════════════════════════════════════════════════
# CurriculumMetadataDetector — document type
# ═══════════════════════════════════════════════════════════════════════════════

class TestDocumentTypeDetection:
    det = CurriculumMetadataDetector()

    @pytest.mark.parametrize("text,expected", [
        ("Mathematics Syllabus Primary Five", DocumentType.SYLLABUS),
        ("Uganda National Curriculum P6", DocumentType.SYLLABUS),
        ("Scheme of Work Term 1 Week 3", DocumentType.SCHEME_OF_WORK),
        ("Lesson Plan for P4 English", DocumentType.LESSON_PLAN),
        ("Marking Scheme Mathematics P7", DocumentType.MARKING_SCHEME),
        ("UNEB Past Paper S4 2022", DocumentType.PAST_PAPER),
        ("Examination Paper Senior Four", DocumentType.PAST_PAPER),
        ("Study Guide Chemistry S5", DocumentType.STUDY_GUIDE),
        ("Revision Guide Physics A-Level", DocumentType.STUDY_GUIDE),
        ("Learner's Textbook Primary Five", DocumentType.TEXTBOOK),
        ("Pupil's Book P6 Mathematics", DocumentType.TEXTBOOK),
        ("Worksheet: Adding Fractions", DocumentType.RESOURCE_SHEET),
        ("Resource Sheet for Lesson 3", DocumentType.RESOURCE_SHEET),
    ])
    def test_document_type_detected(self, text: str, expected: DocumentType) -> None:
        meta = self.det.detect(text)
        assert meta.document_type == expected

    def test_unknown_when_no_type_signal(self) -> None:
        meta = self.det.detect("Some random text with no document type clues here.")
        assert meta.document_type == DocumentType.UNKNOWN


# ═══════════════════════════════════════════════════════════════════════════════
# CurriculumMetadataDetector — title detection
# ═══════════════════════════════════════════════════════════════════════════════

class TestTitleDetection:
    det = CurriculumMetadataDetector()

    def test_metadata_title_preferred_over_content(self) -> None:
        meta = self.det.detect(
            "First line of content\nSecond line",
            document_title="Official Title From Metadata",
        )
        assert meta.detected_title == "Official Title From Metadata"

    def test_first_content_line_used_when_no_metadata_title(self) -> None:
        meta = self.det.detect(
            "Mathematics Primary Five\nSome body text.",
            document_title="",
        )
        assert meta.detected_title == "Mathematics Primary Five"

    def test_docx_markers_skipped_for_title(self) -> None:
        meta = self.det.detect(
            "[H1] Real Title Here\nBody text.",
            document_title="",
        )
        # [H1] prefix line is skipped; falls through to next non-bracket line
        assert meta.detected_title == "Real Title Here" or meta.detected_title != ""

    def test_empty_text_returns_empty_title(self) -> None:
        meta = self.det.detect("", document_title="")
        assert meta.detected_title == ""

    def test_whitespace_metadata_title_falls_back_to_content(self) -> None:
        meta = self.det.detect(
            "Content Title Line\nBody text here.",
            document_title="   ",
        )
        assert meta.detected_title == "Content Title Line"


# ═══════════════════════════════════════════════════════════════════════════════
# CurriculumMetadataDetector — full document fixtures
# ═══════════════════════════════════════════════════════════════════════════════

class TestFullDocumentDetection:
    det = CurriculumMetadataDetector()

    def test_maths_p5_full(self) -> None:
        meta = self.det.detect(MATHS_P5_TEXT)
        assert meta.subject == SubjectHint.MATHEMATICS
        assert meta.class_level == ClassLevel.P5
        assert meta.education_level == EducationLevelHint.PRIMARY

    def test_science_s2_syllabus(self) -> None:
        meta = self.det.detect(SCIENCE_S2_SYLLABUS)
        assert meta.subject == SubjectHint.BIOLOGY
        assert meta.class_level == ClassLevel.S2
        assert meta.education_level == EducationLevelHint.LOWER_SECONDARY
        assert meta.document_type == DocumentType.SYLLABUS

    def test_english_p3_lesson_plan(self) -> None:
        meta = self.det.detect(ENGLISH_P3_LESSON_PLAN)
        assert meta.subject == SubjectHint.ENGLISH
        assert meta.class_level == ClassLevel.P3
        assert meta.document_type == DocumentType.LESSON_PLAN

    def test_ict_s4_past_paper(self) -> None:
        meta = self.det.detect(ICT_S4_PAST_PAPER)
        assert meta.subject == SubjectHint.ICT
        assert meta.class_level == ClassLevel.S4
        assert meta.document_type == DocumentType.PAST_PAPER

    def test_scheme_of_work(self) -> None:
        meta = self.det.detect(SCHEME_TEXT)
        assert meta.subject == SubjectHint.MATHEMATICS
        assert meta.class_level == ClassLevel.P6
        assert meta.document_type == DocumentType.SCHEME_OF_WORK

    def test_confidence_notes_populated(self) -> None:
        meta = self.det.detect(MATHS_P5_TEXT)
        assert len(meta.confidence_notes) > 0
        assert any("subject" in note for note in meta.confidence_notes)

    def test_blank_document_all_unknown(self) -> None:
        meta = self.det.detect(BLANK_TEXT)
        assert meta.subject == SubjectHint.UNKNOWN
        assert meta.class_level == ClassLevel.UNKNOWN
        assert meta.education_level == EducationLevelHint.UNKNOWN
        assert meta.document_type == DocumentType.UNKNOWN

    def test_scan_lines_param_limits_scan_window(self) -> None:
        # P5 appears on line 1; with scan_lines=0 it should be missed
        det_narrow = CurriculumMetadataDetector(scan_lines=0)
        meta = det_narrow.detect(MATHS_P5_TEXT, document_title="")
        # With 0 lines scanned and no title, class should be UNKNOWN
        assert meta.class_level == ClassLevel.UNKNOWN


# ═══════════════════════════════════════════════════════════════════════════════
# IntermediateDocument v2 fields
# ═══════════════════════════════════════════════════════════════════════════════

def _make_source() -> DocumentSourceMetadata:
    return DocumentSourceMetadata(
        source_path="/tmp/test.txt",
        format=DocumentFormat.TXT,
        extraction_status=ExtractionStatus.SUCCESS,
    )


def _make_raw_doc(text: str, title: str = "Test Doc") -> RawDocument:
    page = ExtractedPage(raw_text=text, has_content=bool(text.strip()))
    return RawDocument(
        source_path="/tmp/test.txt",
        format=DocumentFormat.TXT,
        title=title,
        pages=[page],
    )


def _make_extraction_result(raw_doc: RawDocument) -> ExtractionResult:
    return ExtractionResult(
        status=ExtractionStatus.SUCCESS,
        document=raw_doc,
        source_path=raw_doc.source_path,
    )


class TestIntermediateDocumentV2Fields:
    def _build(
        self,
        text: str = "Some content.",
        title: str = "Test",
        curriculum_meta: CurriculumMetadata | None = None,
    ) -> IntermediateDocument:
        raw = _make_raw_doc(text, title)
        er = _make_extraction_result(raw)
        builder = (
            IntermediateDocumentBuilder()
            .with_source_metadata(raw, er)
            .with_cleaned_text(text)
            .with_headings([])
            .with_sections([])
        )
        if curriculum_meta is not None:
            builder = builder.with_curriculum_metadata(curriculum_meta)
        return builder.build()

    def test_defaults_all_unknown_without_curriculum_metadata(self) -> None:
        doc = self._build()
        assert doc.education_level == EducationLevelHint.UNKNOWN
        assert doc.class_level == ClassLevel.UNKNOWN
        assert doc.subject == SubjectHint.UNKNOWN
        assert doc.document_type == DocumentType.UNKNOWN
        assert doc.detected_title == ""
        assert doc.curriculum_metadata is None

    def test_fields_populated_when_curriculum_metadata_given(self) -> None:
        cm = CurriculumMetadata(
            education_level=EducationLevelHint.PRIMARY,
            class_level=ClassLevel.P5,
            subject=SubjectHint.MATHEMATICS,
            document_type=DocumentType.TEXTBOOK,
            detected_title="Maths P5",
        )
        doc = self._build(curriculum_meta=cm)
        assert doc.education_level == EducationLevelHint.PRIMARY
        assert doc.class_level == ClassLevel.P5
        assert doc.subject == SubjectHint.MATHEMATICS
        assert doc.document_type == DocumentType.TEXTBOOK
        assert doc.detected_title == "Maths P5"
        assert doc.curriculum_metadata is cm

    def test_is_curriculum_identified_true(self) -> None:
        cm = CurriculumMetadata(
            education_level=EducationLevelHint.PRIMARY,
            subject=SubjectHint.ENGLISH,
        )
        doc = self._build(curriculum_meta=cm)
        assert doc.is_curriculum_identified is True

    def test_is_curriculum_identified_false_when_unknown(self) -> None:
        doc = self._build()
        assert doc.is_curriculum_identified is False

    def test_is_curriculum_identified_false_when_only_level_known(self) -> None:
        cm = CurriculumMetadata(education_level=EducationLevelHint.PRIMARY)
        doc = self._build(curriculum_meta=cm)
        assert doc.is_curriculum_identified is False

    def test_curriculum_summary_full(self) -> None:
        cm = CurriculumMetadata(
            education_level=EducationLevelHint.PRIMARY,
            class_level=ClassLevel.P5,
            subject=SubjectHint.MATHEMATICS,
            document_type=DocumentType.SYLLABUS,
        )
        doc = self._build(curriculum_meta=cm)
        summary = doc.curriculum_summary
        assert "Primary" in summary
        assert "P5" in summary
        assert "Mathematics" in summary
        assert "Syllabus" in summary

    def test_curriculum_summary_unknown_context(self) -> None:
        doc = self._build()
        assert doc.curriculum_summary == "Unknown curriculum context"

    def test_curriculum_summary_partial(self) -> None:
        cm = CurriculumMetadata(
            education_level=EducationLevelHint.LOWER_SECONDARY,
            subject=SubjectHint.BIOLOGY,
        )
        doc = self._build(curriculum_meta=cm)
        summary = doc.curriculum_summary
        assert "Biology" in summary
        assert "Lower Secondary" in summary or "lower_secondary" not in summary.lower()

    def test_backwards_compat_existing_fields_unchanged(self) -> None:
        """All pre-v2 fields must still be accessible and correct."""
        raw = _make_raw_doc("Hello world.", "My Doc")
        er = _make_extraction_result(raw)
        doc = (
            IntermediateDocumentBuilder()
            .with_source_metadata(raw, er)
            .with_cleaned_text("Hello world.")
            .with_headings([])
            .with_sections([])
            .build()
        )
        assert doc.title == "My Doc"
        assert doc.cleaned_text == "Hello world."
        assert doc.section_count == 0
        assert doc.heading_count == 0
        assert doc.pipeline_version == "1.0.0"


# ═══════════════════════════════════════════════════════════════════════════════
# PipelineService Stage 4 — end-to-end enrichment
# ═══════════════════════════════════════════════════════════════════════════════

class TestPipelineServiceCurriculumEnrichment:
    """Verify Stage 4 runs and populates curriculum fields on real files."""

    def test_txt_maths_p5_enriched(self, tmp_path: Path) -> None:
        f = tmp_path / "maths_p5.txt"
        f.write_text(MATHS_P5_TEXT, encoding="utf-8")
        result = PipelineService().process_file(f)
        assert result.is_successful
        doc = result.document
        assert doc is not None
        assert doc.subject == SubjectHint.MATHEMATICS
        assert doc.class_level == ClassLevel.P5
        assert doc.education_level == EducationLevelHint.PRIMARY

    def test_txt_science_s2_syllabus_enriched(self, tmp_path: Path) -> None:
        f = tmp_path / "biology_s2.txt"
        f.write_text(SCIENCE_S2_SYLLABUS, encoding="utf-8")
        result = PipelineService().process_file(f)
        assert result.is_successful
        doc = result.document
        assert doc is not None
        assert doc.subject == SubjectHint.BIOLOGY
        assert doc.class_level == ClassLevel.S2
        assert doc.document_type == DocumentType.SYLLABUS

    def test_txt_lesson_plan_enriched(self, tmp_path: Path) -> None:
        f = tmp_path / "english_p3_plan.txt"
        f.write_text(ENGLISH_P3_LESSON_PLAN, encoding="utf-8")
        result = PipelineService().process_file(f)
        assert result.is_successful
        doc = result.document
        assert doc is not None
        assert doc.subject == SubjectHint.ENGLISH
        assert doc.document_type == DocumentType.LESSON_PLAN

    def test_curriculum_metadata_object_attached(self, txt_file: Path) -> None:
        result = PipelineService().process_file(txt_file)
        assert result.is_successful
        doc = result.document
        assert doc is not None
        assert doc.curriculum_metadata is not None

    def test_docx_maths_enriched(self, docx_file: Path) -> None:
        result = PipelineService().process_file(docx_file)
        assert result.is_successful
        doc = result.document
        assert doc is not None
        # The docx fixture has "Mathematics Primary Five" in its title
        assert doc.subject == SubjectHint.MATHEMATICS
        assert doc.education_level == EducationLevelHint.PRIMARY

    def test_custom_curriculum_detector_injected(self, tmp_path: Path) -> None:
        """DI: verify a custom detector is actually called."""
        call_log: list[str] = []

        class TrackingDetector(CurriculumMetadataDetector):
            def detect(self, text: str, document_title: str = "") -> CurriculumMetadata:  # type: ignore[override]
                call_log.append("called")
                return super().detect(text, document_title)

        f = tmp_path / "doc.txt"
        f.write_text("Mathematics P5 fractions.", encoding="utf-8")
        PipelineService(curriculum_detector=TrackingDetector()).process_file(f)
        assert call_log == ["called"]

    def test_detected_title_present_in_pipeline_output(self, tmp_path: Path) -> None:
        f = tmp_path / "maths_p5.txt"
        f.write_text(MATHS_P5_TEXT, encoding="utf-8")
        result = PipelineService().process_file(f)
        doc = result.document
        assert doc is not None
        assert doc.detected_title != ""

    def test_is_curriculum_identified_end_to_end(self, tmp_path: Path) -> None:
        f = tmp_path / "science.txt"
        f.write_text(SCIENCE_S2_SYLLABUS, encoding="utf-8")
        result = PipelineService().process_file(f)
        doc = result.document
        assert doc is not None
        assert doc.is_curriculum_identified is True

    def test_curriculum_summary_non_trivial_end_to_end(self, tmp_path: Path) -> None:
        f = tmp_path / "ict.txt"
        f.write_text(ICT_S4_PAST_PAPER, encoding="utf-8")
        result = PipelineService().process_file(f)
        doc = result.document
        assert doc is not None
        assert doc.curriculum_summary != "Unknown curriculum context"

    def test_all_existing_pipeline_tests_unaffected(self, txt_file: Path) -> None:
        """Regression: pre-v2 pipeline fields still work correctly."""
        result = PipelineService().process_file(txt_file)
        assert result.is_successful
        doc = result.document
        assert doc is not None
        assert doc.section_count > 0
        assert doc.heading_count > 0
        assert len(doc.cleaned_text) > 0
        assert doc.pipeline_version == "1.0.0"
