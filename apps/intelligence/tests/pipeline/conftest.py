"""
Shared pytest fixtures for pipeline tests.

Creates real temporary files so extractor tests exercise actual I/O, while
keeping every fixture isolated to the test session's tmp_path directory.
"""

from __future__ import annotations

from pathlib import Path

import pytest

# ── Sample text content ────────────────────────────────────────────────────────

SAMPLE_CURRICULUM_TEXT = """\
Mathematics — Primary Five
==========================

Introduction
------------
This unit introduces learners to fractions and their applications.

## Learning Outcomes
By the end of this topic, the learner should be able to:
- Identify proper and improper fractions
- Add fractions with the same denominator
- Solve word problems involving fractions

## Topic: Fractions

A fraction represents a part of a whole.
The number on top is called the numerator.
The number on the bottom is called the denominator.

## Examples
1. Write 3/4 as a fraction in words: three quarters
2. Add 1/5 + 2/5 = 3/5

## Exercises
1. Simplify 6/8
2. Add 2/7 + 3/7

## Summary
Fractions represent parts of a whole.
The denominator shows how many equal parts.
The numerator shows how many parts are taken.

## Assessment
Answer the following questions:
1. What is 1/4 + 2/4?
2. Is 5/3 a proper or improper fraction?
"""

SAMPLE_MESSY_TEXT = (
    "LEARNING OUTCOMES\r\n"
    "By the end of this lesson, learners will:\r\n"
    "  -  identify\tkey vocabulary  \r\n"
    "\r\n"
    "\r\n"
    "\r\n"
    "Page 1\n"
    "42\n"
    "Page 3 of 10\n"
    "Uganda National Curriculum\n"
    "NCDC 2018\n"
    "\u201cSmarts quotes\u201d and \u2014 em-dashes and \ufb01 ligatures\n"
    "Normal line of content here.\n"
)

SAMPLE_DOCX_HEADING_TEXT = """\
[H1] Mathematics Primary Five
[H2] Introduction
This unit covers fractions.

[H2] Learning Outcomes
By the end learners should add fractions.

[H3] Topic: Proper Fractions
A proper fraction has numerator less than denominator.

[H2] Summary
Fractions represent parts of a whole.
"""


# ── File fixtures ──────────────────────────────────────────────────────────────

@pytest.fixture()
def txt_file(tmp_path: Path) -> Path:
    """A well-formed UTF-8 text file with curriculum content."""
    p = tmp_path / "mathematics_p5.txt"
    p.write_text(SAMPLE_CURRICULUM_TEXT, encoding="utf-8")
    return p


@pytest.fixture()
def markdown_file(tmp_path: Path) -> Path:
    """A well-formed Markdown file with curriculum content."""
    p = tmp_path / "mathematics_p5.md"
    p.write_text(SAMPLE_CURRICULUM_TEXT, encoding="utf-8")
    return p


@pytest.fixture()
def latin1_txt_file(tmp_path: Path) -> Path:
    """A latin-1 encoded text file (non-UTF-8)."""
    p = tmp_path / "latin1_doc.txt"
    p.write_bytes("Caf\xe9 curriculum content with accented chars.\nMore content here.\n".encode("latin-1"))
    return p


@pytest.fixture()
def empty_txt_file(tmp_path: Path) -> Path:
    """An empty text file."""
    p = tmp_path / "empty.txt"
    p.write_text("", encoding="utf-8")
    return p


@pytest.fixture()
def whitespace_txt_file(tmp_path: Path) -> Path:
    """A text file containing only whitespace."""
    p = tmp_path / "whitespace.txt"
    p.write_text("   \n\t\n   ", encoding="utf-8")
    return p


@pytest.fixture()
def pdf_file(tmp_path: Path) -> Path:
    """
    A minimal but valid PDF with one page of text.
    Built programmatically so the test suite has no binary assets to manage.
    """
    # Minimal PDF structure that pypdf can parse and extract text from
    content_stream = b"BT /F1 12 Tf 72 720 Td (Mathematics Primary Five Curriculum) Tj ET"
    content_len = len(content_stream)

    pdf = (
        b"%PDF-1.4\n"
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792]"
        b" /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n"
        + b"4 0 obj\n<< /Length " + str(content_len).encode() + b" >>\nstream\n"
        + content_stream + b"\nendstream\nendobj\n"
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n"
        b"xref\n0 6\n"
        b"0000000000 65535 f \n"
        b"0000000009 00000 n \n"
        b"0000000058 00000 n \n"
        b"0000000115 00000 n \n"
        b"0000000266 00000 n \n"
        b"0000000360 00000 n \n"
        b"trailer\n<< /Size 6 /Root 1 0 R >>\n"
        b"startxref\n432\n%%EOF\n"
    )
    p = tmp_path / "sample.pdf"
    p.write_bytes(pdf)
    return p


@pytest.fixture()
def docx_file(tmp_path: Path) -> Path:
    """A DOCX file with heading styles and body paragraphs."""
    import docx as python_docx

    doc = python_docx.Document()
    doc.core_properties.title = "Mathematics Primary Five"
    doc.core_properties.author = "NCDC Uganda"

    doc.add_heading("Mathematics Primary Five", level=1)
    doc.add_heading("Introduction", level=2)
    doc.add_paragraph("This unit covers fractions and their real-world applications.")
    doc.add_heading("Learning Outcomes", level=2)
    doc.add_paragraph("By the end of this topic, learners should add fractions.")
    doc.add_heading("Topic: Fractions", level=3)
    doc.add_paragraph("A fraction is a part of a whole number.")
    doc.add_heading("Summary", level=2)
    doc.add_paragraph("Fractions represent parts of a whole.")

    path = tmp_path / "mathematics_p5.docx"
    doc.save(str(path))
    return path


@pytest.fixture()
def missing_file(tmp_path: Path) -> Path:
    """A path that does not exist on disk."""
    return tmp_path / "does_not_exist.txt"


@pytest.fixture()
def curriculum_text() -> str:
    return SAMPLE_CURRICULUM_TEXT


@pytest.fixture()
def messy_text() -> str:
    return SAMPLE_MESSY_TEXT


@pytest.fixture()
def docx_heading_text() -> str:
    return SAMPLE_DOCX_HEADING_TEXT
