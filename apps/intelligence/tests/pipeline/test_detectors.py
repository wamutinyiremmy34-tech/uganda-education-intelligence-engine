"""
Unit tests for pipeline detectors — headings, sections, and curriculum classifier.
"""

from __future__ import annotations

import pytest

from app.pipeline.detectors.curriculum import CurriculumSectionClassifier
from app.pipeline.detectors.headings import HeadingDetector
from app.pipeline.detectors.sections import SectionDetector
from app.pipeline.models import HeadingLevel, SectionType

# ═══════════════════════════════════════════════════════════════════════════════
# HeadingDetector
# ═══════════════════════════════════════════════════════════════════════════════

class TestHeadingDetector:
    def _detect(self, text: str):
        return HeadingDetector().detect(text)

    # ── DOCX style markers ────────────────────────────────────────────────────

    def test_docx_h1_marker(self) -> None:
        headings = self._detect("[H1] Mathematics Primary Five\nSome body text.")
        assert len(headings) >= 1
        h = headings[0]
        assert h.text == "Mathematics Primary Five"
        assert h.level == HeadingLevel.H1
        assert h.detection_method == "docx_style_marker"

    def test_docx_h2_marker(self) -> None:
        headings = self._detect("[H2] Introduction\nBody text here.")
        assert any(h.level == HeadingLevel.H2 for h in headings)

    def test_docx_h3_marker(self) -> None:
        headings = self._detect("[H3] Sub-section Title\nBody.")
        assert any(h.level == HeadingLevel.H3 for h in headings)

    def test_multiple_docx_markers(self, docx_heading_text: str) -> None:
        headings = self._detect(docx_heading_text)
        levels = {h.level for h in headings}
        assert HeadingLevel.H1 in levels
        assert HeadingLevel.H2 in levels

    # ── Markdown ATX headings ─────────────────────────────────────────────────

    def test_markdown_h1(self) -> None:
        headings = self._detect("# Chapter One\nContent here.")
        assert any(h.level == HeadingLevel.H1 and h.detection_method == "markdown_atx"
                   for h in headings)

    def test_markdown_h2(self) -> None:
        headings = self._detect("## Section Two\nContent.")
        assert any(h.level == HeadingLevel.H2 for h in headings)

    def test_markdown_h3(self) -> None:
        headings = self._detect("### Sub-section\nContent.")
        assert any(h.level == HeadingLevel.H3 for h in headings)

    def test_markdown_heading_text_extracted(self) -> None:
        headings = self._detect("## Learning Outcomes\nContent.")
        assert any(h.text == "Learning Outcomes" for h in headings)

    # ── Setext headings ───────────────────────────────────────────────────────

    def test_setext_equals_h1(self) -> None:
        text = "Mathematics Chapter\n==================\nBody content here."
        headings = self._detect(text)
        assert any(
            h.level == HeadingLevel.H1 and h.detection_method == "setext_equals"
            for h in headings
        )

    def test_setext_dash_h2(self) -> None:
        text = "Introduction\n------------\nBody content here."
        headings = self._detect(text)
        assert any(
            h.level == HeadingLevel.H2 and h.detection_method == "setext_dash"
            for h in headings
        )

    def test_setext_heading_text_extracted(self) -> None:
        text = "Topic Overview\n==============\nSome content."
        headings = self._detect(text)
        assert any(h.text == "Topic Overview" for h in headings)

    # ── ALL-CAPS headings ─────────────────────────────────────────────────────

    def test_all_caps_detected(self) -> None:
        headings = self._detect("LEARNING OUTCOMES\nBy the end of this unit...")
        assert any(h.detection_method == "all_caps" for h in headings)

    def test_all_caps_level_is_h2(self) -> None:
        headings = self._detect("TOPIC ONE: FRACTIONS\nContent here.")
        caps_headings = [h for h in headings if h.detection_method == "all_caps"]
        if caps_headings:
            assert caps_headings[0].level == HeadingLevel.H2

    def test_short_all_caps_not_detected(self) -> None:
        # 3 chars or fewer should not trigger
        headings = self._detect("ABC\nContent.")
        assert not any(
            h.detection_method == "all_caps" and h.text == "ABC"
            for h in headings
        )

    # ── Ordering ──────────────────────────────────────────────────────────────

    def test_headings_ordered_by_line_number(self) -> None:
        text = "[H1] Title\n[H2] Section\n[H3] Sub"
        headings = self._detect(text)
        line_nums = [h.line_number for h in headings]
        assert line_nums == sorted(line_nums)

    def test_no_double_detection(self) -> None:
        text = "[H1] Title\nContent\n[H2] Section"
        headings = self._detect(text)
        line_nums = [h.line_number for h in headings]
        assert len(line_nums) == len(set(line_nums))

    def test_empty_text_returns_no_headings(self) -> None:
        assert self._detect("") == []

    def test_plain_body_text_returns_no_headings(self) -> None:
        text = "The learner should identify fractions.\nFractions are parts of a whole."
        # No headings expected in plain body paragraphs
        headings = self._detect(text)
        assert all(h.detection_method != "docx_style_marker" for h in headings)


# ═══════════════════════════════════════════════════════════════════════════════
# CurriculumSectionClassifier
# ═══════════════════════════════════════════════════════════════════════════════

class TestCurriculumSectionClassifier:
    clf = CurriculumSectionClassifier()

    @pytest.mark.parametrize("heading,expected", [
        ("Learning Outcomes", SectionType.LEARNING_OUTCOMES),
        ("By the end of this lesson", SectionType.LEARNING_OUTCOMES),
        ("Objectives", SectionType.OBJECTIVES),
        ("Aims and Purpose", SectionType.OBJECTIVES),
        ("Topic 1: Fractions", SectionType.TOPIC),
        ("Sub-topic: Proper Fractions", SectionType.SUB_TOPIC),
        ("Unit 3: Geometry", SectionType.TOPIC),
        ("Chapter 5: Algebra", SectionType.TOPIC),
        ("Classroom Activities", SectionType.ACTIVITIES),
        ("Exercise 1", SectionType.EXERCISES),
        ("Worked Examples", SectionType.EXAMPLES),
        ("Assessment Questions", SectionType.ASSESSMENT),
        ("Self-check Quiz", SectionType.ASSESSMENT),
        ("Summary", SectionType.SUMMARY),
        ("Key Points to Remember", SectionType.SUMMARY),
        ("References", SectionType.REFERENCES),
        ("Further Reading", SectionType.REFERENCES),
        ("Introduction", SectionType.INTRODUCTION),
        ("Background Information", SectionType.INTRODUCTION),
        ("Overview", SectionType.INTRODUCTION),
        ("Content Notes", SectionType.CONTENT),
        ("Xyzzy Florp Blargh", SectionType.UNKNOWN),
    ])
    def test_classify(self, heading: str, expected: SectionType) -> None:
        assert self.clf.classify(heading) == expected

    def test_classify_case_insensitive(self) -> None:
        assert self.clf.classify("LEARNING OUTCOMES") == SectionType.LEARNING_OUTCOMES
        assert self.clf.classify("learning outcomes") == SectionType.LEARNING_OUTCOMES
        assert self.clf.classify("Learning Outcomes") == SectionType.LEARNING_OUTCOMES

    def test_classify_many(self) -> None:
        headings = ["Learning Outcomes", "Summary", "Assessment"]
        results = self.clf.classify_many(headings)
        assert results == [
            SectionType.LEARNING_OUTCOMES,
            SectionType.SUMMARY,
            SectionType.ASSESSMENT,
        ]

    def test_unknown_heading_returns_unknown(self) -> None:
        assert self.clf.classify("Completely Random Heading Text") == SectionType.UNKNOWN

    def test_learning_outcomes_priority_over_objectives(self) -> None:
        # "Learning Outcomes and Objectives" — should match learning_outcomes first
        result = self.clf.classify("Learning Outcomes and Objectives")
        assert result == SectionType.LEARNING_OUTCOMES


# ═══════════════════════════════════════════════════════════════════════════════
# SectionDetector
# ═══════════════════════════════════════════════════════════════════════════════

class TestSectionDetector:
    def _detect(self, text: str):
        headings = HeadingDetector().detect(text)
        return SectionDetector().detect(text, headings), headings

    def test_sections_not_empty_for_structured_text(
        self, curriculum_text: str
    ) -> None:
        sections, _ = self._detect(curriculum_text)
        assert len(sections) > 0

    def test_preamble_section_when_content_before_first_heading(self) -> None:
        text = "This is an intro paragraph.\n\n## Section One\nBody here."
        sections, _ = self._detect(text)
        preamble = [s for s in sections if s.is_preamble]
        assert len(preamble) == 1
        assert "intro paragraph" in preamble[0].body

    def test_no_preamble_when_heading_is_first(self) -> None:
        text = "## Section One\nBody here.\n## Section Two\nMore body."
        sections, _ = self._detect(text)
        preamble = [s for s in sections if s.is_preamble]
        assert len(preamble) == 0

    def test_section_body_contains_correct_text(self) -> None:
        text = "[H2] Learning Outcomes\nLearners will identify fractions.\n[H2] Summary\nKey points here."
        sections, _ = self._detect(text)
        lo_sections = [s for s in sections if s.section_type == SectionType.LEARNING_OUTCOMES]
        assert len(lo_sections) >= 1
        assert "identify fractions" in lo_sections[0].body

    def test_section_types_detected_in_curriculum_text(
        self, curriculum_text: str
    ) -> None:
        sections, _ = self._detect(curriculum_text)
        types = {s.section_type for s in sections}
        # Our sample text has Summary, Assessment, Examples, Exercises, Learning Outcomes
        assert SectionType.SUMMARY in types
        assert SectionType.ASSESSMENT in types

    def test_sections_ordered_by_start_line(
        self, curriculum_text: str
    ) -> None:
        sections, _ = self._detect(curriculum_text)
        start_lines = [s.start_line for s in sections]
        assert start_lines == sorted(start_lines)

    def test_word_count_property(self) -> None:
        text = "[H2] Summary\nThis has five words here."
        sections, _ = self._detect(text)
        summary = [s for s in sections if s.section_type == SectionType.SUMMARY]
        assert summary[0].word_count > 0

    def test_no_headings_yields_single_content_section(self) -> None:
        text = "Just some plain body text here without any headings at all."
        headings = HeadingDetector().detect(text)
        sections = SectionDetector().detect(text, headings)
        # All content, no headings → single CONTENT section (preamble)
        assert len(sections) == 1
        assert sections[0].section_type == SectionType.CONTENT

    def test_empty_text_yields_no_sections(self) -> None:
        headings = HeadingDetector().detect("")
        sections = SectionDetector().detect("", headings)
        assert sections == []
