"""
Section detector — groups lines of cleaned text into typed document sections.

A section is a contiguous block of text under a heading.  The detector uses
the heading list produced by ``HeadingDetector`` and the ``SectionType``
classifier from ``curriculum.py`` to label each block.

Output: an ordered list of ``DetectedSection`` objects, each containing:
  - the section heading (or ``None`` for the preamble before the first heading)
  - the body text
  - the inferred ``SectionType``
  - start and end line numbers
"""

from __future__ import annotations

from dataclasses import dataclass

from app.pipeline.detectors.headings import DetectedHeading
from app.pipeline.models import HeadingLevel, SectionType

# ── Data model ─────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class DetectedSection:
    """A titled block of text within the document."""

    heading_text: str | None       # None for the preamble section
    heading_level: HeadingLevel | None
    body: str                      # cleaned text of the section body
    section_type: SectionType      # classified type
    start_line: int                # 0-based, inclusive
    end_line: int                  # 0-based, inclusive
    heading_line: int | None       # line number of the heading itself

    @property
    def is_preamble(self) -> bool:
        return self.heading_text is None

    @property
    def word_count(self) -> int:
        return len(self.body.split())


# ── Detector ───────────────────────────────────────────────────────────────────

class SectionDetector:
    """
    Split a cleaned document into sections using detected headings as boundaries.

    Usage::

        heading_detector = HeadingDetector()
        section_detector = SectionDetector()

        headings = heading_detector.detect(text)
        sections = section_detector.detect(text, headings)
    """

    def detect(
        self,
        text: str,
        headings: list[DetectedHeading],
    ) -> list[DetectedSection]:
        """
        Segment *text* into sections bounded by *headings*.

        Args:
            text:     Cleaned document text.
            headings: Ordered heading list from ``HeadingDetector.detect()``.

        Returns:
            Ordered list of ``DetectedSection`` objects.
        """
        from app.pipeline.detectors.curriculum import CurriculumSectionClassifier

        classifier = CurriculumSectionClassifier()
        lines = text.split("\n")
        total_lines = len(lines)
        sections: list[DetectedSection] = []

        # Build boundary list: [(heading_line_number, heading_object), ...]
        boundaries = [(h.line_number for h in headings)]  # noqa: redundant—use list below
        boundary_list = [(h.line_number, h) for h in headings]

        # ── Preamble: text before the first heading ────────────────────────────
        first_boundary = boundary_list[0][0] if boundary_list else total_lines
        preamble_lines = lines[:first_boundary]
        preamble_text = "\n".join(preamble_lines).strip()

        if preamble_text:
            sections.append(DetectedSection(
                heading_text=None,
                heading_level=None,
                body=preamble_text,
                section_type=SectionType.CONTENT,
                start_line=0,
                end_line=max(first_boundary - 1, 0),
                heading_line=None,
            ))

        # ── Headed sections ────────────────────────────────────────────────────
        for idx, (heading_line, heading) in enumerate(boundary_list):
            # Body starts on the line AFTER the heading
            body_start = heading_line + 1

            # Body ends just before the next heading (or end of document)
            if idx + 1 < len(boundary_list):
                body_end = boundary_list[idx + 1][0]
            else:
                body_end = total_lines

            body_lines = lines[body_start:body_end]
            body_text = "\n".join(body_lines).strip()

            section_type = classifier.classify(heading.text)

            sections.append(DetectedSection(
                heading_text=heading.text,
                heading_level=heading.level,
                body=body_text,
                section_type=section_type,
                start_line=heading_line,
                end_line=body_end - 1,
                heading_line=heading_line,
            ))

        return sections
