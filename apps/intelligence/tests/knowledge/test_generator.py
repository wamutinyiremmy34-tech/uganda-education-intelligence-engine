"""
Tests for the CKO generator (app.knowledge.generator).

Covers: single-topic documents, multi-topic documents, missing curriculum
metadata, structurally invalid/empty documents, and validation failures —
both at the mapper/extraction level and at the GenerationValidator level.
"""

from __future__ import annotations

import pytest

from app.knowledge.generator.generator import CKOGenerator
from app.knowledge.generator.mapper import (
    extract_assessment_items,
    infer_bloom_level,
    split_into_topic_blocks,
    split_outcome_lines,
)
from app.knowledge.generator.validator import GenerationValidator
from app.knowledge.schemas.content import AssessmentItem
from app.knowledge.schemas.curriculum import Curriculum, Subject, Topic
from app.knowledge.schemas.enums import AssessmentItemType, DifficultyLevel
from app.knowledge.schemas.metadata import CKOMetadata
from app.pipeline.detectors.curriculum import CurriculumMetadata
from app.pipeline.models import (
    ClassLevel,
    DocumentFormat,
    DocumentType,
    EducationLevelHint,
    ExtractionStatus,
    SectionType,
    SubjectHint,
)
from app.pipeline.transformers.intermediate import (
    DocumentSourceMetadata,
    IntermediateDocument,
    IntermediateSection,
)

# ══════════════════════════════════════════════════════════════════════════════
# Helpers
# ══════════════════════════════════════════════════════════════════════════════


def _section(
    section_type: SectionType,
    body: str,
    heading: str | None = None,
    start_line: int = 0,
    end_line: int = 0,
) -> IntermediateSection:
    return IntermediateSection(
        heading=heading,
        section_type=section_type,
        body=body,
        start_line=start_line,
        end_line=end_line,
    )


def _document(
    sections: list[IntermediateSection],
    *,
    title: str = "Mathematics Primary Five",
    education_level: EducationLevelHint = EducationLevelHint.PRIMARY,
    class_level: ClassLevel = ClassLevel.P5,
    subject: SubjectHint = SubjectHint.MATHEMATICS,
    document_type: DocumentType = DocumentType.SYLLABUS,
    cleaned_text: str | None = None,
) -> IntermediateDocument:
    source = DocumentSourceMetadata(
        source_path="/tmp/mathematics_p5.txt",
        format=DocumentFormat.TXT,
        extraction_status=ExtractionStatus.SUCCESS,
        total_pages=1,
    )
    text = cleaned_text if cleaned_text is not None else ("\n\n".join(s.body for s in sections) or "")
    return IntermediateDocument(
        title=title,
        source=source,
        headings=[],
        sections=sections,
        cleaned_text=text,
        detected_title=title,
        education_level=education_level,
        class_level=class_level,
        subject=subject,
        document_type=document_type,
        curriculum_metadata=CurriculumMetadata(
            education_level=education_level,
            class_level=class_level,
            subject=subject,
            document_type=document_type,
            detected_title=title,
        ),
    )


def _single_topic_sections() -> list[IntermediateSection]:
    return [
        _section(
            SectionType.TOPIC,
            heading="Fractions",
            body="A fraction represents a part of a whole.",
        ),
        _section(
            SectionType.LEARNING_OUTCOMES,
            heading="Learning Outcomes",
            body=(
                "By the end of this topic, the learner should be able to:\n"
                "- Identify proper and improper fractions\n"
                "- Add fractions with the same denominator\n"
            ),
        ),
        _section(
            SectionType.EXAMPLES,
            heading="Examples",
            body="Adding 1/5 + 2/5 gives 3/5.",
        ),
        _section(
            SectionType.ASSESSMENT,
            heading="Assessment",
            body=(
                "Q1. Which of these is a proper fraction?\n"
                "A) 7/4\n"
                "B) 2/5\n"
                "C) 9/2\n"
                "Answer: B\n"
                "Explanation: A proper fraction has a numerator smaller than its denominator.\n"
            ),
        ),
        _section(
            SectionType.SUMMARY,
            heading="Summary",
            body="Fractions represent parts of a whole.",
        ),
    ]


def _multi_topic_sections() -> list[IntermediateSection]:
    return [
        _section(SectionType.TOPIC, heading="Fractions", body="A fraction is part of a whole."),
        _section(
            SectionType.LEARNING_OUTCOMES,
            heading="Learning Outcomes",
            body="- Identify proper fractions\n- Add simple fractions together\n",
        ),
        _section(SectionType.EXAMPLES, heading="Examples", body="1/2 + 1/2 = 1"),
        _section(SectionType.TOPIC, heading="Decimals", body="A decimal is another way to write a fraction."),
        _section(
            SectionType.LEARNING_OUTCOMES,
            heading="Learning Outcomes",
            body="- Convert fractions to decimal numbers\n- Compare two decimal numbers\n",
        ),
        _section(SectionType.EXAMPLES, heading="Examples", body="0.5 is the same as 1/2."),
    ]


# ══════════════════════════════════════════════════════════════════════════════
# Single-topic document
# ══════════════════════════════════════════════════════════════════════════════


class TestSingleTopicDocument:
    def test_generates_exactly_one_cko(self) -> None:
        document = _document(_single_topic_sections())
        result = CKOGenerator().generate(document)

        assert result.is_successful, [o.errors for o in result.outcomes] + result.document_errors
        assert len(result.ckos) == 1

    def test_topic_and_outcomes_mapped_from_source_text(self) -> None:
        document = _document(_single_topic_sections())
        cko = CKOGenerator().generate(document).ckos[0]

        assert cko.topic.name == "Fractions"
        statements = {lo.statement for lo in cko.topic.learning_outcomes}
        assert statements == {
            "Identify proper and improper fractions",
            "Add fractions with the same denominator",
        }

    def test_knowledge_content_and_assessment_populated(self) -> None:
        document = _document(_single_topic_sections())
        cko = CKOGenerator().generate(document).ckos[0]

        assert len(cko.knowledge_content) >= 1
        assert len(cko.assessment_items) == 1
        assert cko.assessment_items[0].item_type == AssessmentItemType.MULTIPLE_CHOICE

    def test_at_least_one_competency_derived(self) -> None:
        document = _document(_single_topic_sections())
        cko = CKOGenerator().generate(document).ckos[0]

        assert len(cko.competencies) == 1


# ══════════════════════════════════════════════════════════════════════════════
# Multi-topic document
# ══════════════════════════════════════════════════════════════════════════════


class TestMultiTopicDocument:
    def test_generates_one_cko_per_topic(self) -> None:
        document = _document(_multi_topic_sections())
        result = CKOGenerator().generate(document)

        assert result.is_successful, [o.errors for o in result.outcomes] + result.document_errors
        assert len(result.ckos) == 2

        titles = {cko.topic.name for cko in result.ckos}
        assert titles == {"Fractions", "Decimals"}

    def test_topics_do_not_share_learning_outcomes(self) -> None:
        document = _document(_multi_topic_sections())
        result = CKOGenerator().generate(document)

        fractions = next(c for c in result.ckos if c.topic.name == "Fractions")
        decimals = next(c for c in result.ckos if c.topic.name == "Decimals")

        fractions_statements = {lo.statement for lo in fractions.topic.learning_outcomes}
        decimals_statements = {lo.statement for lo in decimals.topic.learning_outcomes}

        assert fractions_statements.isdisjoint(decimals_statements)
        assert "Convert fractions to decimal numbers" in decimals_statements

    def test_subject_topics_field_is_scoped_to_own_topic(self) -> None:
        document = _document(_multi_topic_sections())
        result = CKOGenerator().generate(document)

        for cko in result.ckos:
            assert [t.code for t in cko.subject.topics] == [cko.topic.code]


# ══════════════════════════════════════════════════════════════════════════════
# Missing metadata
# ══════════════════════════════════════════════════════════════════════════════


class TestMissingMetadata:
    def test_unknown_education_level_is_rejected(self) -> None:
        document = _document(
            _single_topic_sections(), education_level=EducationLevelHint.UNKNOWN
        )
        result = CKOGenerator().generate(document)

        assert not result.is_successful
        assert result.ckos == []
        assert result.outcomes == []
        assert any("education_level" in e for e in result.document_errors)

    def test_unknown_subject_is_rejected(self) -> None:
        document = _document(_single_topic_sections(), subject=SubjectHint.UNKNOWN)
        result = CKOGenerator().generate(document)

        assert not result.is_successful
        assert result.ckos == []
        assert any("subject" in e for e in result.document_errors)

    def test_both_unknown_reports_both_reasons(self) -> None:
        document = _document(
            _single_topic_sections(),
            education_level=EducationLevelHint.UNKNOWN,
            subject=SubjectHint.UNKNOWN,
        )
        result = CKOGenerator().generate(document)

        assert len(result.document_errors) >= 2


# ══════════════════════════════════════════════════════════════════════════════
# Invalid / empty document
# ══════════════════════════════════════════════════════════════════════════════


class TestInvalidDocument:
    def test_document_with_no_sections_is_rejected(self) -> None:
        document = _document([], cleaned_text="")
        result = CKOGenerator().generate(document)

        assert not result.is_successful
        assert result.ckos == []
        assert result.document_errors

    def test_topic_with_no_extractable_content_fails_without_blocking_others(self) -> None:
        sections = [
            _section(SectionType.TOPIC, heading="Empty Topic", body=""),
            _section(SectionType.TOPIC, heading="Fractions", body="A fraction is part of a whole."),
            _section(
                SectionType.LEARNING_OUTCOMES,
                heading="Learning Outcomes",
                body="- Identify proper fractions\n",
            ),
        ]
        document = _document(sections)
        result = CKOGenerator().generate(document)

        assert not result.is_successful
        assert len(result.outcomes) == 2

        failed = [o for o in result.outcomes if not o.is_successful]
        succeeded = [o for o in result.outcomes if o.is_successful]
        assert len(failed) == 1
        assert len(succeeded) == 1
        assert "no extractable knowledge content" in failed[0].errors[0]


# ══════════════════════════════════════════════════════════════════════════════
# Bloom's level inference
# ══════════════════════════════════════════════════════════════════════════════


class TestBloomLevelInference:
    @pytest.mark.parametrize(
        ("statement", "expected"),
        [
            ("Identify proper and improper fractions", DifficultyLevel.REMEMBER),
            ("Explain how fractions represent parts of a whole", DifficultyLevel.UNDERSTAND),
            ("Solve word problems involving fractions", DifficultyLevel.APPLY),
            ("Compare and contrast two fractions with different denominators", DifficultyLevel.ANALYSE),
            ("Evaluate the reasonableness of a fraction estimate", DifficultyLevel.EVALUATE),
            ("Design a fraction word problem for classmates", DifficultyLevel.CREATE),
            ("A statement without any recognised verb here", DifficultyLevel.UNDERSTAND),
        ],
    )
    def test_infer_bloom_level(self, statement: str, expected: DifficultyLevel) -> None:
        assert infer_bloom_level(statement) == expected


# ══════════════════════════════════════════════════════════════════════════════
# Learning outcome line splitting
# ══════════════════════════════════════════════════════════════════════════════


class TestOutcomeLineSplitting:
    def test_splits_bulleted_lines_and_skips_preamble(self) -> None:
        body = (
            "By the end of this topic, the learner should be able to:\n"
            "- Identify proper and improper fractions\n"
            "- Add fractions with the same denominator\n"
        )
        assert split_outcome_lines(body) == [
            "Identify proper and improper fractions",
            "Add fractions with the same denominator",
        ]

    def test_skips_fragments_shorter_than_minimum_length(self) -> None:
        assert split_outcome_lines("- ok\n- Identify proper fractions\n") == [
            "Identify proper fractions"
        ]


# ══════════════════════════════════════════════════════════════════════════════
# Assessment Q/A extraction
# ══════════════════════════════════════════════════════════════════════════════


class TestAssessmentExtraction:
    def test_multiple_choice_extraction(self) -> None:
        body = (
            "Q1. Which of these is a proper fraction?\n"
            "A) 7/4\n"
            "B) 2/5\n"
            "C) 9/2\n"
            "Answer: B\n"
            "Explanation: A proper fraction has a numerator smaller than its denominator.\n"
        )
        items, warnings = extract_assessment_items(body, DifficultyLevel.REMEMBER)

        assert warnings == []
        assert len(items) == 1
        assert items[0].item_type == AssessmentItemType.MULTIPLE_CHOICE
        assert items[0].correct_answer == "2/5"
        assert items[0].correct_answer in items[0].options

    def test_true_false_extraction(self) -> None:
        body = (
            "Q: A fraction with equal numerator and denominator equals one.\n"
            "Answer: True\n"
            "Explanation: When numerator equals denominator, the value is exactly one whole.\n"
        )
        items, warnings = extract_assessment_items(body, DifficultyLevel.UNDERSTAND)

        assert warnings == []
        assert len(items) == 1
        assert items[0].item_type == AssessmentItemType.TRUE_FALSE
        assert items[0].correct_answer == "True"
        assert items[0].options == ["True", "False"]

    def test_short_answer_extraction(self) -> None:
        body = (
            "Q: Define numerator.\n"
            "Answer: The top number in a fraction.\n"
            "Explanation: It shows how many parts are being counted.\n"
        )
        items, warnings = extract_assessment_items(body, DifficultyLevel.UNDERSTAND)

        assert warnings == []
        assert len(items) == 1
        assert items[0].item_type == AssessmentItemType.SHORT_ANSWER
        assert items[0].correct_answer == "The top number in a fraction."

    def test_missing_answer_key_is_skipped_with_warning(self) -> None:
        body = "Q1. What is 1/4 + 2/4?\n"
        items, warnings = extract_assessment_items(body, DifficultyLevel.APPLY)

        assert items == []
        assert len(warnings) == 1
        assert "no answer key" in warnings[0]

    def test_missing_explanation_is_skipped_with_warning(self) -> None:
        body = "Q1. What is 1/4 + 2/4?\nAnswer: 3/4\n"
        items, warnings = extract_assessment_items(body, DifficultyLevel.APPLY)

        assert items == []
        assert len(warnings) == 1
        assert "no explanation" in warnings[0]

    def test_unresolvable_mcq_answer_is_skipped_with_warning(self) -> None:
        body = (
            "Q1. Which of these is a proper fraction?\n"
            "A) 7/4\n"
            "B) 2/5\n"
            "Answer: D\n"
            "Explanation: Not one of the listed options.\n"
        )
        items, warnings = extract_assessment_items(body, DifficultyLevel.REMEMBER)

        assert items == []
        assert len(warnings) == 1
        assert "could not resolve" in warnings[0]

    def test_sequential_codes_start_from_given_index(self) -> None:
        body = (
            "Q1. Define numerator.\nAnswer: Top number.\nExplanation: It counts parts.\n"
            "Q2. Define denominator.\nAnswer: Bottom number.\nExplanation: It counts total parts.\n"
        )
        items, _ = extract_assessment_items(body, DifficultyLevel.UNDERSTAND, start_index=5)

        assert [item.code for item in items] == ["Q-005", "Q-006"]


# ══════════════════════════════════════════════════════════════════════════════
# Topic block splitting
# ══════════════════════════════════════════════════════════════════════════════


class TestTopicBlockSplitting:
    def test_no_topic_heading_yields_single_implicit_block(self) -> None:
        document = _document(
            [_section(SectionType.CONTENT, body="Some content with no topic heading.")]
        )
        blocks = split_into_topic_blocks(document)

        assert len(blocks) == 1
        assert blocks[0].heading_section is None

    def test_leading_sections_attach_to_first_block(self) -> None:
        document = _document(
            [
                _section(SectionType.INTRODUCTION, heading="Introduction", body="General intro."),
                _section(SectionType.TOPIC, heading="Fractions", body="Body text."),
            ]
        )
        blocks = split_into_topic_blocks(document)

        assert len(blocks) == 1
        assert any(s.section_type == SectionType.INTRODUCTION for s in blocks[0].all_sections)

    def test_topic_label_prefix_is_stripped_from_title(self) -> None:
        document = _document(
            [_section(SectionType.TOPIC, heading="Topic: Fractions", body="Body text.")]
        )
        blocks = split_into_topic_blocks(document)

        assert blocks[0].title == "Fractions"


# ══════════════════════════════════════════════════════════════════════════════
# GenerationValidator — validation failures
# ══════════════════════════════════════════════════════════════════════════════


class TestGenerationValidator:
    def test_pydantic_construction_error_is_returned_without_raising(
        self,
        valid_metadata: CKOMetadata,
        valid_curriculum: Curriculum,
        valid_subject: Subject,
        valid_topic: Topic,
        valid_competency: object,
    ) -> None:
        validator = GenerationValidator()

        outcome = validator.build_and_validate(
            metadata=valid_metadata,
            curriculum=valid_curriculum,
            subject=valid_subject,
            topic=valid_topic,
            competencies=[valid_competency],
            knowledge_content=[],  # violates min_length=1
            assessment_items=[],
            overall_difficulty=DifficultyLevel.APPLY,
        )

        assert not outcome.is_valid
        assert outcome.cko is None
        assert outcome.errors

    def test_registry_rule_violation_is_returned_without_raising(
        self,
        valid_metadata: CKOMetadata,
        valid_curriculum: Curriculum,
        valid_subject: Subject,
        valid_topic: Topic,
        valid_competency: object,
        valid_knowledge_content: object,
    ) -> None:
        validator = GenerationValidator()
        bad_item = AssessmentItem(
            code="Q-999",
            question="A question referencing an outcome that does not exist?",
            item_type=AssessmentItemType.SHORT_ANSWER,
            difficulty=DifficultyLevel.APPLY,
            correct_answer="Anything",
            explanation="Explanation text long enough to pass validation.",
            learning_outcome_codes=["LO-DOES-NOT-EXIST"],
        )

        outcome = validator.build_and_validate(
            metadata=valid_metadata,
            curriculum=valid_curriculum,
            subject=valid_subject,
            topic=valid_topic,  # only declares LO-001
            competencies=[valid_competency],
            knowledge_content=[valid_knowledge_content],
            assessment_items=[bad_item],
            overall_difficulty=DifficultyLevel.APPLY,
        )

        assert not outcome.is_valid
        assert outcome.cko is None
        assert any("LO-DOES-NOT-EXIST" in e for e in outcome.errors)
