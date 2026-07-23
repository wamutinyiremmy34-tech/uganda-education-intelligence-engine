"""
Unit tests for pipeline/cleaners/text_cleaner.py

Covers each cleaning stage independently, combined cleaning, and the
CleaningResult dataclass properties.
"""

from __future__ import annotations

from app.pipeline.cleaners.text_cleaner import CleaningResult, TextCleaner


class TestCleaningResult:
    def test_was_changed_true(self) -> None:
        r = CleaningResult("abc", "ab", ["stage"])
        assert r.was_changed is True

    def test_was_changed_false(self) -> None:
        r = CleaningResult("abc", "abc", [])
        assert r.was_changed is False

    def test_length_reduction(self) -> None:
        r = CleaningResult("abcde", "ab", [])
        assert r.length_reduction == 3

    def test_original_and_cleaned_length(self) -> None:
        r = CleaningResult("hello", "hi", [])
        assert r.original_length == 5
        assert r.cleaned_length == 2


class TestLineEndingNormalisation:
    def test_crlf_to_lf(self) -> None:
        result = TextCleaner().clean("line1\r\nline2\r\nline3")
        assert "\r" not in result.cleaned_text
        assert result.cleaned_text == "line1\nline2\nline3"

    def test_cr_only_to_lf(self) -> None:
        result = TextCleaner().clean("line1\rline2")
        assert "\r" not in result.cleaned_text

    def test_clean_lf_unchanged(self) -> None:
        text = "line1\nline2\nline3"
        result = TextCleaner().clean(text)
        assert result.cleaned_text == text


class TestFormFeedReplacement:
    def test_form_feed_becomes_double_newline(self) -> None:
        result = TextCleaner().clean("page1\x0cpage2")
        assert "\x0c" not in result.cleaned_text
        assert "page1" in result.cleaned_text
        assert "page2" in result.cleaned_text


class TestTabExpansion:
    def test_tabs_replaced_with_spaces(self) -> None:
        result = TextCleaner().clean("col1\tcol2\tcol3")
        assert "\t" not in result.cleaned_text
        assert "col1" in result.cleaned_text


class TestControlCharacterRemoval:
    def test_null_bytes_removed(self) -> None:
        result = TextCleaner().clean("hello\x00world")
        assert "\x00" not in result.cleaned_text
        assert "helloworld" in result.cleaned_text

    def test_bell_char_removed(self) -> None:
        result = TextCleaner().clean("text\x07more")
        assert "\x07" not in result.cleaned_text

    def test_lf_preserved(self) -> None:
        result = TextCleaner().clean("line1\nline2")
        assert "\n" in result.cleaned_text


class TestOCRFixes:
    def test_fi_ligature_replaced(self) -> None:
        result = TextCleaner().clean("\ufb01ne")
        assert "\ufb01" not in result.cleaned_text
        assert "fine" in result.cleaned_text

    def test_fl_ligature_replaced(self) -> None:
        result = TextCleaner().clean("\ufb02oor")
        assert "\ufb02" not in result.cleaned_text

    def test_smart_quotes_to_straight(self) -> None:
        result = TextCleaner().clean("\u201cHello\u201d")
        assert "\u201c" not in result.cleaned_text
        assert '"Hello"' in result.cleaned_text

    def test_em_dash_to_hyphen(self) -> None:
        result = TextCleaner().clean("word\u2014word")
        assert "\u2014" not in result.cleaned_text
        assert "word-word" in result.cleaned_text

    def test_non_breaking_space_to_regular(self) -> None:
        result = TextCleaner().clean("hello\u00a0world")
        assert "\u00a0" not in result.cleaned_text

    def test_soft_hyphen_removed(self) -> None:
        result = TextCleaner().clean("hyp\u00adhen")
        assert "\u00ad" not in result.cleaned_text

    def test_replacement_char_removed(self) -> None:
        result = TextCleaner().clean("text\ufffdmore")
        assert "\ufffd" not in result.cleaned_text


class TestPageNumberRemoval:
    def test_standalone_integer_removed(self) -> None:
        text = "Content line\n42\nMore content"
        result = TextCleaner().clean(text)
        lines = result.cleaned_text.split("\n")
        assert "42" not in lines

    def test_page_footer_removed(self) -> None:
        text = "Content\nPage 3 of 10\nMore content"
        result = TextCleaner().clean(text)
        assert "Page 3 of 10" not in result.cleaned_text

    def test_ncdc_header_removed(self) -> None:
        text = "Content\nUganda National Curriculum\nMore content"
        result = TextCleaner().clean(text)
        assert "Uganda National Curriculum" not in result.cleaned_text

    def test_ncdc_year_header_removed(self) -> None:
        text = "Content\nNCDC 2018\nMore content"
        result = TextCleaner().clean(text)
        assert "NCDC 2018" not in result.cleaned_text

    def test_ministry_header_removed(self) -> None:
        text = "Lesson\nMinistry of Education\nContent"
        result = TextCleaner().clean(text)
        assert "Ministry of Education" not in result.cleaned_text

    def test_content_lines_preserved(self) -> None:
        text = "The learner will identify 42 types of fractions."
        result = TextCleaner().clean(text)
        # "42" inside a sentence must NOT be removed
        assert "42" in result.cleaned_text


class TestBlankLineCollapse:
    def test_three_blank_lines_become_two(self) -> None:
        text = "para1\n\n\n\npara2"
        result = TextCleaner().clean(text)
        assert "\n\n\n" not in result.cleaned_text

    def test_two_blank_lines_kept(self) -> None:
        text = "para1\n\npara2"
        result = TextCleaner().clean(text)
        assert "para1" in result.cleaned_text
        assert "para2" in result.cleaned_text


class TestInterwordSpaceNormalisation:
    def test_multiple_spaces_collapsed(self) -> None:
        result = TextCleaner().clean("word1   word2   word3")
        assert "   " not in result.cleaned_text
        assert "word1 word2 word3" in result.cleaned_text


class TestTrailingWhitespace:
    def test_trailing_spaces_stripped(self) -> None:
        result = TextCleaner().clean("line1   \nline2  \nline3")
        for line in result.cleaned_text.split("\n"):
            assert not line.endswith(" "), f"Trailing space in: {repr(line)}"


class TestEdgeStripping:
    def test_leading_blank_lines_stripped(self) -> None:
        result = TextCleaner().clean("\n\n\nContent here")
        assert not result.cleaned_text.startswith("\n")

    def test_trailing_blank_lines_stripped(self) -> None:
        result = TextCleaner().clean("Content here\n\n\n")
        assert not result.cleaned_text.endswith("\n")


class TestChangesTracking:
    def test_changes_list_populated(self, messy_text: str) -> None:
        result = TextCleaner().clean(messy_text)
        assert len(result.changes) > 0

    def test_clean_text_produces_no_changes(self) -> None:
        clean = "Simple clean text with no issues."
        result = TextCleaner().clean(clean)
        assert result.cleaned_text == clean

    def test_clean_page_returns_string(self) -> None:
        text = "hello\r\nworld"
        cleaned = TextCleaner().clean_page(text)
        assert isinstance(cleaned, str)
        assert "\r" not in cleaned


class TestFullCleaningPipeline:
    def test_messy_text_fully_cleaned(self, messy_text: str) -> None:
        result = TextCleaner().clean(messy_text)
        ct = result.cleaned_text
        # CRLF gone
        assert "\r" not in ct
        # Page numbers gone
        assert "Page 1" not in ct
        assert "NCDC 2018" not in ct
        # Smart quotes fixed
        assert "\u201c" not in ct
        assert "\u201d" not in ct
        # Em-dash fixed
        assert "\u2014" not in ct
        # Content preserved
        assert "Normal line of content here" in ct
