"""
Heading detector — identifies heading lines within cleaned document text.

Detection strategies (applied in priority order):
  1. Explicit DOCX style markers left by the extractor: ``[H1]``, ``[H2]``, etc.
  2. ALL-CAPS lines shorter than 80 characters (common in Ugandan curriculum PDFs)
  3. Lines followed by a rule of ``=`` or ``-`` characters (Setext-style headings)
  4. Lines beginning with Markdown-style ``#`` prefixes
  5. Short lines (≤ 60 chars) with title-case that are surrounded by blank lines

Each detected heading carries its line number (0-based), text, and inferred level.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.pipeline.models import HeadingLevel

# ── Data model ─────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class DetectedHeading:
    """A heading identified within a document."""

    text: str
    level: HeadingLevel
    line_number: int           # 0-based line index in the cleaned text
    detection_method: str      # which strategy identified this heading
    raw_line: str = ""         # the original line before any stripping


# ── Compiled patterns ──────────────────────────────────────────────────────────

# DOCX extractor style markers
_DOCX_HEADING = re.compile(r"^\[H([1-4])\]\s*(.+)$")

# Markdown ATX headings
_MD_HEADING = re.compile(r"^(#{1,4})\s+(.+)$")

# Setext underline: === or --- on the NEXT line
_SETEXT_EQUALS = re.compile(r"^={3,}\s*$")
_SETEXT_DASH = re.compile(r"^-{3,}\s*$")

# ALL-CAPS heuristic: line is all caps, no digits-only, not too short
_ALL_CAPS = re.compile(r"^[A-Z][A-Z\s\d\(\)\-\:\/\.\,]{2,79}$")

# Title-case heuristic: most words start with uppercase
_TITLE_CASE = re.compile(r"^([A-Z][a-z]+\s+){2,}")


def _level_from_hash(hashes: str) -> HeadingLevel:
    n = len(hashes)
    return {1: HeadingLevel.H1, 2: HeadingLevel.H2, 3: HeadingLevel.H3}.get(
        n, HeadingLevel.H4
    )


def _level_from_int(n: int) -> HeadingLevel:
    return {1: HeadingLevel.H1, 2: HeadingLevel.H2, 3: HeadingLevel.H3, 4: HeadingLevel.H4}.get(
        n, HeadingLevel.H4
    )


# ── Detector ───────────────────────────────────────────────────────────────────

class HeadingDetector:
    """
    Detect headings in a block of cleaned plain text.

    Usage::

        detector = HeadingDetector()
        headings = detector.detect(cleaned_text)
    """

    def detect(self, text: str) -> list[DetectedHeading]:
        """
        Return all headings found in *text*, ordered by line number.

        Args:
            text: Cleaned document text (newline-separated lines).

        Returns:
            List of ``DetectedHeading`` in document order.
        """
        lines = text.split("\n")
        headings: list[DetectedHeading] = []
        used_lines: set[int] = set()  # prevent double-detection

        # ── Pass 1: explicit DOCX markers ─────────────────────────────────────
        for i, line in enumerate(lines):
            m = _DOCX_HEADING.match(line)
            if m:
                headings.append(DetectedHeading(
                    text=m.group(2).strip(),
                    level=_level_from_int(int(m.group(1))),
                    line_number=i,
                    detection_method="docx_style_marker",
                    raw_line=line,
                ))
                used_lines.add(i)

        # ── Pass 2: Markdown ATX headings ─────────────────────────────────────
        for i, line in enumerate(lines):
            if i in used_lines:
                continue
            m = _MD_HEADING.match(line)
            if m:
                headings.append(DetectedHeading(
                    text=m.group(2).strip(),
                    level=_level_from_hash(m.group(1)),
                    line_number=i,
                    detection_method="markdown_atx",
                    raw_line=line,
                ))
                used_lines.add(i)

        # ── Pass 3: Setext underlines ──────────────────────────────────────────
        for i, line in enumerate(lines[:-1]):
            if i in used_lines:
                continue
            next_line = lines[i + 1]
            stripped = line.strip()
            if not stripped:
                continue
            if _SETEXT_EQUALS.match(next_line):
                headings.append(DetectedHeading(
                    text=stripped,
                    level=HeadingLevel.H1,
                    line_number=i,
                    detection_method="setext_equals",
                    raw_line=line,
                ))
                used_lines.add(i)
                used_lines.add(i + 1)
            elif _SETEXT_DASH.match(next_line):
                headings.append(DetectedHeading(
                    text=stripped,
                    level=HeadingLevel.H2,
                    line_number=i,
                    detection_method="setext_dash",
                    raw_line=line,
                ))
                used_lines.add(i)
                used_lines.add(i + 1)

        # ── Pass 4: ALL-CAPS lines ────────────────────────────────────────────
        for i, line in enumerate(lines):
            if i in used_lines:
                continue
            stripped = line.strip()
            if _ALL_CAPS.match(stripped) and len(stripped) >= 4:
                headings.append(DetectedHeading(
                    text=stripped,
                    level=HeadingLevel.H2,
                    line_number=i,
                    detection_method="all_caps",
                    raw_line=line,
                ))
                used_lines.add(i)

        # ── Pass 5: Title-case short lines surrounded by blank lines ──────────
        for i, line in enumerate(lines):
            if i in used_lines:
                continue
            stripped = line.strip()
            if not stripped or len(stripped) > 60:
                continue
            prev_blank = (i == 0) or (not lines[i - 1].strip())
            next_blank = (i == len(lines) - 1) or (not lines[i + 1].strip())
            if prev_blank and next_blank and _TITLE_CASE.match(stripped):
                headings.append(DetectedHeading(
                    text=stripped,
                    level=HeadingLevel.H3,
                    line_number=i,
                    detection_method="title_case_isolated",
                    raw_line=line,
                ))
                used_lines.add(i)

        return sorted(headings, key=lambda h: h.line_number)
