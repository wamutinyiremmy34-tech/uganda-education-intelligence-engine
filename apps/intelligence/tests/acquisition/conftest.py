"""
Shared fixtures for Knowledge Acquisition Platform tests.

Uses real curriculum-shaped text so the full pipeline (extraction,
cleaning, curriculum detection, CKO generation) genuinely succeeds
end-to-end — the same style of fixture as ``tests/pipeline/conftest.py``.
"""

from __future__ import annotations

from pathlib import Path

import pytest

MATHEMATICS_SYLLABUS_TEXT = """\
Mathematics Primary Five Syllabus
==================================

Introduction
------------
This unit introduces learners to fractions and their applications.

## Learning Outcomes
By the end of this topic, the learner should be able to:
- Identify proper and improper fractions
- Add fractions with the same denominator

## Topic: Fractions

A fraction represents a part of a whole.
The number on top is called the numerator.
The number on the bottom is called the denominator.

## Examples
1. Write 3/4 as a fraction in words: three quarters
2. Add 1/5 + 2/5 = 3/5

## Assessment
Answer the following questions:
1. What is 1/4 + 2/4?
2. Is 5/3 a proper or improper fraction?
"""

ENGLISH_SYLLABUS_TEXT = """\
English Primary Five Syllabus
==============================

Introduction
------------
This unit introduces learners to nouns and their uses.

## Learning Outcomes
By the end of this topic, the learner should be able to:
- Identify common and proper nouns

## Topic: Nouns

A noun is a naming word for a person, place, or thing.

## Examples
1. "Kampala" is a proper noun.
2. "City" is a common noun.

## Assessment
Answer the following questions:
1. Give an example of a proper noun.
2. Give an example of a common noun.
"""


@pytest.fixture()
def mathematics_syllabus_file(tmp_path: Path) -> Path:
    path = tmp_path / "mathematics_p5_syllabus.txt"
    path.write_text(MATHEMATICS_SYLLABUS_TEXT, encoding="utf-8")
    return path


@pytest.fixture()
def english_syllabus_file(tmp_path: Path) -> Path:
    path = tmp_path / "english_p5_syllabus.txt"
    path.write_text(ENGLISH_SYLLABUS_TEXT, encoding="utf-8")
    return path


@pytest.fixture()
def empty_file(tmp_path: Path) -> Path:
    path = tmp_path / "empty.txt"
    path.write_text("", encoding="utf-8")
    return path


@pytest.fixture()
def unsupported_format_file(tmp_path: Path) -> Path:
    path = tmp_path / "notes.xyz"
    path.write_text("Some content.", encoding="utf-8")
    return path
