"""
Tests for KnowledgeService — bridges app.pipeline and app.knowledge.generator.

Includes one true end-to-end test (real file → PipelineService → CKOGenerator)
to prove the whole chain works together, plus traceability field checks.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.knowledge.services.knowledge_service import KnowledgeService

CURRICULUM_TEXT = """\
Mathematics -- Primary Five
===========================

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

## Examples
Adding 1/5 + 2/5 gives 3/5.

## Assessment
Q1. Which of the following is a proper fraction?
A) 7/4
B) 2/5
C) 9/2
Answer: B
Explanation: A proper fraction has a numerator smaller than its denominator.

## Summary
Fractions represent parts of a whole.
"""


@pytest.fixture()
def curriculum_file(tmp_path: Path) -> Path:
    path = tmp_path / "mathematics_p5.txt"
    path.write_text(CURRICULUM_TEXT, encoding="utf-8")
    return path


class TestGenerateFromFile:
    def test_end_to_end_pipeline_to_cko(self, curriculum_file: Path) -> None:
        service = KnowledgeService()
        result = service.generate_from_file(curriculum_file)

        assert result.is_successful, (
            result.document_errors or [o.errors for o in result.outcomes]
        )
        assert len(result.ckos) >= 1

        cko = result.ckos[0]
        assert cko.subject.subject_area.value == "mathematics"
        assert cko.metadata.source == str(curriculum_file.resolve())

    def test_missing_file_is_reported_as_document_error_not_an_exception(
        self, tmp_path: Path
    ) -> None:
        missing = tmp_path / "does_not_exist.txt"
        service = KnowledgeService()

        result = service.generate_from_file(missing)

        assert not result.is_successful
        assert result.ckos == []
        assert result.document_errors

    def test_unsupported_extension_is_reported_as_document_error(
        self, tmp_path: Path
    ) -> None:
        unsupported = tmp_path / "notes.xyz"
        unsupported.write_text("irrelevant content", encoding="utf-8")
        service = KnowledgeService()

        result = service.generate_from_file(unsupported)

        assert not result.is_successful
        assert result.ckos == []
        assert result.document_errors


class TestTraceability:
    def test_traceability_fields_present_on_generated_cko(
        self, curriculum_file: Path
    ) -> None:
        service = KnowledgeService()
        result = service.generate_from_file(curriculum_file)
        cko = result.ckos[0]

        # Source document
        assert cko.metadata.source == str(curriculum_file.resolve())
        # Page reference (best-effort line locator; pipeline has no page boundaries
        # once text has been cleaned and concatenated)
        assert cko.metadata.source_page is not None
        # Document title
        assert cko.metadata.extra["document_title"]
        # Generator version
        assert cko.metadata.extra["generator_version"]
        assert cko.metadata.created_by.startswith("cko-generator/")
        # Timestamp
        assert cko.metadata.created_at is not None
        assert cko.metadata.updated_at is not None
