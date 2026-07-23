"""
TextCleaner — normalises raw extracted text for downstream processing.

Cleaning stages (applied in order):
  1. Normalise line endings  (CRLF / CR  →  LF)
  2. Expand / collapse tabs  (tab  →  space)
  3. Remove null bytes and other non-printable control characters
  4. Strip trailing whitespace from every line
  5. Remove page-number lines  (standalone integers, common footer patterns)
  6. Remove common OCR artefacts  (ligature fixups, em-dash normalisation, etc.)
  7. Collapse runs of 3+ blank lines down to 2
  8. Strip leading / trailing blank lines from the whole document
  9. Normalise inter-word spaces  (2+ spaces  →  1)

Each stage is implemented as a small, independently testable private method.
``CleaningResult`` carries both the cleaned text and a summary of what changed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# ── Result model ───────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class CleaningResult:
    """Outcome of a single cleaning pass."""

    original_text: str
    cleaned_text: str
    changes: list[str] = field(default_factory=list)

    @property
    def was_changed(self) -> bool:
        return self.original_text != self.cleaned_text

    @property
    def original_length(self) -> int:
        return len(self.original_text)

    @property
    def cleaned_length(self) -> int:
        return len(self.cleaned_text)

    @property
    def length_reduction(self) -> int:
        return self.original_length - self.cleaned_length


# ── Compiled patterns ──────────────────────────────────────────────────────────

# Standalone page-number line: optional whitespace, digits only, optional trailing dot
_PAGE_NUMBER_LINE = re.compile(r"^\s*\d{1,4}\.?\s*$")

# Common footer/header patterns found in NCDC documents
_FOOTER_PATTERNS = re.compile(
    r"^\s*("
    r"page\s+\d+(\s+of\s+\d+)?"          # "Page 3 of 10"
    r"|uganda\s+national\s+curriculum"     # NCDC header line
    r"|ministry\s+of\s+education"          # Ministry header
    r"|ncdc\s+\d{4}"                       # "NCDC 2018"
    r"|©.{0,60}"                           # copyright line
    r"|all\s+rights\s+reserved"
    r")\s*$",
    re.IGNORECASE,
)

# Non-printable control characters except LF (\x0A) and FF (\x0C)
_CONTROL_CHARS = re.compile(r"[\x00-\x09\x0B\x0D-\x1F\x7F]")

# 3+ consecutive blank lines
_EXCESSIVE_BLANK_LINES = re.compile(r"\n{3,}")

# 2+ spaces within a line (not at start — preserve indentation context)
_MULTI_SPACE = re.compile(r"(?<!\n)  +")

# OCR artefacts: common ligature mis-encodings and encoding garbage
_OCR_FIXES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\ufb01"), "fi"),    # ﬁ ligature
    (re.compile(r"\ufb02"), "fl"),    # ﬂ ligature
    (re.compile(r"\ufb00"), "ff"),    # ﬀ ligature
    (re.compile(r"\ufb03"), "ffi"),   # ﬃ ligature
    (re.compile(r"\ufb04"), "ffl"),   # ﬄ ligature
    (re.compile(r"\u2019|\u2018"), "'"),   # smart single quotes → apostrophe
    (re.compile(r"\u201c|\u201d"), '"'),   # smart double quotes → straight
    (re.compile(r"\u2013|\u2014"), "-"),   # en-dash / em-dash → hyphen
    (re.compile(r"\u2022|\u2023|\u25e6"), "*"),  # bullet variants → asterisk
    (re.compile(r"\u00a0"), " "),     # non-breaking space → regular space
    (re.compile(r"\u00ad"), ""),      # soft hyphen → removed
    (re.compile(r"\ufffd"), ""),      # Unicode replacement char → removed
    # Garbled sequences from bad PDF extraction: repeated spaces (not newlines) around single chars
    (re.compile(r"([a-zA-Z])[^\S\n]{2,}([a-zA-Z])"), r"\1 \2"),
]

# Form-feed character used as page separator by PDF extractor
_FORM_FEED = re.compile(r"\x0c")


class TextCleaner:
    """
    Stateless text normalisation pipeline.

    Usage::

        cleaner = TextCleaner()
        result = cleaner.clean(raw_text)
        print(result.cleaned_text)

    All methods are pure functions; ``TextCleaner`` holds no mutable state
    and is safe to reuse across threads.
    """

    def clean(self, text: str) -> CleaningResult:
        """
        Run all cleaning stages against *text*.

        Returns a ``CleaningResult`` containing the cleaned text and a
        human-readable log of which changes were applied.
        """
        changes: list[str] = []
        current = text

        stages = [
            ("Normalise line endings", self._normalise_line_endings),
            ("Replace form-feeds", self._replace_form_feeds),
            ("Expand tabs", self._expand_tabs),
            ("Remove control characters", self._remove_control_chars),
            ("Apply OCR fixes", self._apply_ocr_fixes),
            ("Strip trailing whitespace per line", self._strip_trailing_whitespace),
            ("Remove page-number lines", self._remove_page_number_lines),
            ("Remove header/footer lines", self._remove_footer_lines),
            ("Collapse excessive blank lines", self._collapse_blank_lines),
            ("Normalise inter-word spaces", self._normalise_spaces),
            ("Strip document edges", self._strip_edges),
        ]

        for label, stage_fn in stages:
            after = stage_fn(current)
            if after != current:
                changes.append(label)
                current = after

        return CleaningResult(
            original_text=text,
            cleaned_text=current,
            changes=changes,
        )

    def clean_page(self, raw_text: str) -> str:
        """Convenience wrapper — returns only the cleaned string."""
        return self.clean(raw_text).cleaned_text

    # ── Private stage implementations ─────────────────────────────────────────

    @staticmethod
    def _normalise_line_endings(text: str) -> str:
        return text.replace("\r\n", "\n").replace("\r", "\n")

    @staticmethod
    def _replace_form_feeds(text: str) -> str:
        """Replace page-separator form-feeds with a double newline."""
        return _FORM_FEED.sub("\n\n", text)

    @staticmethod
    def _expand_tabs(text: str) -> str:
        return text.replace("\t", " ")

    @staticmethod
    def _remove_control_chars(text: str) -> str:
        return _CONTROL_CHARS.sub("", text)

    @staticmethod
    def _apply_ocr_fixes(text: str) -> str:
        for pattern, replacement in _OCR_FIXES:
            text = pattern.sub(replacement, text)
        return text

    @staticmethod
    def _strip_trailing_whitespace(text: str) -> str:
        return "\n".join(line.rstrip() for line in text.split("\n"))

    @staticmethod
    def _remove_page_number_lines(text: str) -> str:
        lines = text.split("\n")
        return "\n".join(
            line for line in lines if not _PAGE_NUMBER_LINE.match(line)
        )

    @staticmethod
    def _remove_footer_lines(text: str) -> str:
        lines = text.split("\n")
        return "\n".join(
            line for line in lines if not _FOOTER_PATTERNS.match(line)
        )

    @staticmethod
    def _collapse_blank_lines(text: str) -> str:
        return _EXCESSIVE_BLANK_LINES.sub("\n\n", text)

    @staticmethod
    def _normalise_spaces(text: str) -> str:
        return _MULTI_SPACE.sub(" ", text)

    @staticmethod
    def _strip_edges(text: str) -> str:
        return text.strip()
