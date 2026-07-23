"""
Unit tests for knowledge/schemas/.

Covers:
- Successful object creation for every model
- Field validation failures (missing required, bad enum, constraint violations)
- Pydantic v2 model_validator and field_validator behaviour
- Enum serialisation to string values
"""

from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from app.knowledge.schemas.content import AssessmentItem, KnowledgeContent
from app.knowledge.schemas.curriculum import (
    Curriculum,
    EducationLevelInfo,
    LearningOutcome,
    Subject,
    Topic,
)
from app.knowledge.schemas.enums import (
    AssessmentItemType,
    CKOStatus,
    ContentType,
    DifficultyLevel,
    EducationLevel,
    Language,
    SubjectArea,
)
from app.knowledge.schemas.metadata import CKOMetadata

# ═══════════════════════════════════════════════════════════════════════════════
# Enum tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestEnums:
    def test_education_level_values_are_strings(self) -> None:
        assert EducationLevel.PRIMARY == "primary"
        assert EducationLevel.LOWER_SECONDARY == "lower_secondary"

    def test_subject_area_values_are_strings(self) -> None:
        assert SubjectArea.MATHEMATICS == "mathematics"
        assert SubjectArea.ICT == "ict"

    def test_difficulty_level_bloom_ordering(self) -> None:
        levels = list(DifficultyLevel)
        assert levels[0] == DifficultyLevel.REMEMBER
        assert levels[-1] == DifficultyLevel.CREATE

    def test_cko_status_values(self) -> None:
        assert CKOStatus.DRAFT == "draft"
        assert CKOStatus.PUBLISHED == "published"

    def test_language_codes_are_bcp47(self) -> None:
        assert Language.ENGLISH == "en"
        assert Language.LUGANDA == "lg"

    def test_assessment_item_type_values(self) -> None:
        assert AssessmentItemType.MULTIPLE_CHOICE == "multiple_choice"
        assert AssessmentItemType.TRUE_FALSE == "true_false"
        assert AssessmentItemType.SHORT_ANSWER == "short_answer"


# ═══════════════════════════════════════════════════════════════════════════════
# CKOMetadata tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestCKOMetadata:
    def test_default_construction(self) -> None:
        m = CKOMetadata()
        assert m.id  # non-empty UUID
        assert m.version == "1.0.0"
        assert m.schema_version == "1.0.0"
        assert m.created_by == "ueie-system"
        assert m.is_verified is False
        assert m.tags == []
        assert m.extra == {}

    def test_id_is_unique_per_instance(self) -> None:
        assert CKOMetadata().id != CKOMetadata().id

    def test_explicit_fields_accepted(self) -> None:
        m = CKOMetadata(
            id="cko-mth-001",
            version="2.1.0",
            created_by="ncdc",
            curriculum_code="P5-MTH-001",
            tags=["maths", "p5"],
            is_verified=True,
        )
        assert m.id == "cko-mth-001"
        assert m.version == "2.1.0"
        assert m.is_verified is True
        assert "maths" in m.tags

    def test_bare_integer_version_normalised(self) -> None:
        m = CKOMetadata(version="2")
        assert m.version == "2.0.0"

    def test_invalid_version_format_raises(self) -> None:
        with pytest.raises(ValidationError, match="version"):
            CKOMetadata(version="not-a-version")

    def test_tags_are_deduplicated_and_lowercased(self) -> None:
        m = CKOMetadata(tags=["Maths", "maths", "MATHS", "geometry"])
        assert m.tags == ["maths", "geometry"]

    def test_blank_tags_are_removed(self) -> None:
        m = CKOMetadata(tags=["  ", "science", ""])
        assert m.tags == ["science"]

    def test_updated_at_before_created_at_raises(self) -> None:
        now = datetime.now(tz=UTC)
        with pytest.raises(ValidationError, match="updated_at"):
            CKOMetadata(
                created_at=now,
                updated_at=now - timedelta(hours=1),
            )

    def test_source_and_source_page_optional(self) -> None:
        m = CKOMetadata()
        assert m.source is None
        assert m.source_page is None

    def test_extra_dict_accepts_arbitrary_keys(self) -> None:
        m = CKOMetadata(extra={"custom_field": 42, "reviewer": "Dr. Nakato"})
        assert m.extra["custom_field"] == 42


# ═══════════════════════════════════════════════════════════════════════════════
# LearningOutcome tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestLearningOutcome:
    def test_valid_outcome(self) -> None:
        lo = LearningOutcome(
            code="LO-001",
            statement="Calculate the perimeter of a rectangle given its dimensions.",
            bloom_level=DifficultyLevel.APPLY,
        )
        assert lo.code == "LO-001"
        assert lo.bloom_level == DifficultyLevel.APPLY

    def test_missing_code_raises(self) -> None:
        with pytest.raises(ValidationError):
            LearningOutcome(  # type: ignore[call-arg]
                statement="Some statement that is long enough.",
                bloom_level=DifficultyLevel.REMEMBER,
            )

    def test_statement_too_short_raises(self) -> None:
        with pytest.raises(ValidationError, match="statement"):
            LearningOutcome(
                code="LO-X",
                statement="Too short",  # < 10 chars
                bloom_level=DifficultyLevel.REMEMBER,
            )

    def test_invalid_bloom_level_raises(self) -> None:
        with pytest.raises(ValidationError):
            LearningOutcome(
                code="LO-001",
                statement="A valid outcome statement here.",
                bloom_level="synthesise",  # not a valid enum value  # type: ignore[arg-type]
            )

    def test_immutability(self, valid_learning_outcome: LearningOutcome) -> None:
        with pytest.raises((ValidationError, TypeError)):
            valid_learning_outcome.code = "LO-CHANGED"  # type: ignore[misc]


# ═══════════════════════════════════════════════════════════════════════════════
# Topic tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestTopic:
    def test_valid_topic(self, valid_topic: Topic) -> None:
        assert valid_topic.code == "T-001"
        assert len(valid_topic.learning_outcomes) == 1

    def test_duplicate_outcome_codes_raises(
        self, valid_learning_outcome: LearningOutcome
    ) -> None:
        with pytest.raises(ValidationError, match="Duplicate"):
            Topic(
                code="T-X",
                name="Duplicate Outcomes Topic",
                description="Topic with duplicate outcome codes.",
                difficulty=DifficultyLevel.REMEMBER,
                learning_outcomes=[
                    valid_learning_outcome,
                    valid_learning_outcome,  # same code
                ],
            )

    def test_estimated_hours_below_minimum_raises(
        self, valid_learning_outcome: LearningOutcome
    ) -> None:
        with pytest.raises(ValidationError, match="estimated_hours"):
            Topic(
                code="T-X",
                name="Short Topic",
                description="Topic with invalid hours.",
                difficulty=DifficultyLevel.REMEMBER,
                learning_outcomes=[valid_learning_outcome],
                estimated_hours=0.1,  # < 0.25 minimum
            )

    def test_prerequisite_codes_allowed(self) -> None:
        lo = LearningOutcome(
            code="LO-001",
            statement="Valid outcome statement for this topic.",
            bloom_level=DifficultyLevel.REMEMBER,
        )
        t = Topic(
            code="T-002",
            name="Advanced Topic",
            description="A topic that depends on another.",
            difficulty=DifficultyLevel.APPLY,
            learning_outcomes=[lo],
            prerequisite_topic_codes=["T-001"],
        )
        assert "T-001" in t.prerequisite_topic_codes


# ═══════════════════════════════════════════════════════════════════════════════
# Subject tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestSubject:
    def test_valid_subject(self, valid_subject: Subject) -> None:
        assert valid_subject.subject_area == SubjectArea.MATHEMATICS
        assert valid_subject.education_level.level == EducationLevel.PRIMARY

    def test_missing_required_fields_raises(self) -> None:
        with pytest.raises(ValidationError):
            Subject(  # type: ignore[call-arg]
                code="X",
                name="Incomplete Subject",
                # subject_area missing
                # education_level missing
                description="A subject without required fields.",
            )

    def test_duplicate_topic_codes_raises(
        self, valid_education_level: EducationLevelInfo, valid_topic: Topic
    ) -> None:
        with pytest.raises(ValidationError, match="Duplicate"):
            Subject(
                code="MTH-P5",
                name="Mathematics",
                subject_area=SubjectArea.MATHEMATICS,
                education_level=valid_education_level,
                description="Subject with duplicate topic codes.",
                topics=[valid_topic, valid_topic],
            )

    def test_description_too_short_raises(
        self, valid_education_level: EducationLevelInfo
    ) -> None:
        with pytest.raises(ValidationError):
            Subject(
                code="MTH-P5",
                name="Mathematics",
                subject_area=SubjectArea.MATHEMATICS,
                education_level=valid_education_level,
                description="Short",  # < 10 chars
            )


# ═══════════════════════════════════════════════════════════════════════════════
# Curriculum tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestCurriculum:
    def test_valid_curriculum(self, valid_curriculum: Curriculum) -> None:
        assert valid_curriculum.code == "UG-PRI-2018"
        assert valid_curriculum.year == 2018
        assert valid_curriculum.country == "Uganda"

    def test_year_before_range_raises(self) -> None:
        with pytest.raises(ValidationError, match="year"):
            Curriculum(
                code="OLD",
                name="Old Curriculum",
                authority="Ministry of Education",
                year=1940,  # < 1960
            )

    def test_year_after_range_raises(self) -> None:
        with pytest.raises(ValidationError, match="year"):
            Curriculum(
                code="FUTURE",
                name="Future Curriculum",
                authority="Ministry of Education",
                year=2200,  # > 2100
            )


# ═══════════════════════════════════════════════════════════════════════════════
# KnowledgeContent tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestKnowledgeContent:
    def test_valid_concept_block(self, valid_knowledge_content: KnowledgeContent) -> None:
        assert valid_knowledge_content.content_type == ContentType.CONCEPT
        assert len(valid_knowledge_content.body) > 10

    def test_worked_example_type_requires_examples(self) -> None:
        with pytest.raises(ValidationError, match="worked_examples"):
            KnowledgeContent(
                content_type=ContentType.WORKED_EXAMPLE,
                title="Worked Example Block",
                body="This is a valid body with enough content to pass length check.",
                worked_examples=[],  # must have at least one
            )

    def test_worked_example_type_with_examples_passes(self) -> None:
        kc = KnowledgeContent(
            content_type=ContentType.WORKED_EXAMPLE,
            title="Valid Worked Example",
            body="This block contains a solved problem for the learner.",
            worked_examples=["Step 1: Identify. Step 2: Calculate. Step 3: Verify."],
        )
        assert kc.content_type == ContentType.WORKED_EXAMPLE
        assert len(kc.worked_examples) == 1

    def test_empty_worked_example_string_raises(self) -> None:
        with pytest.raises(ValidationError, match="worked example"):
            KnowledgeContent(
                content_type=ContentType.CONCEPT,
                title="Content With Blank Example",
                body="This body is valid and long enough for the field check.",
                worked_examples=["   "],  # blank string
            )

    def test_body_too_short_raises(self) -> None:
        with pytest.raises(ValidationError, match="body"):
            KnowledgeContent(
                content_type=ContentType.FACT,
                title="Short Body",
                body="Too short",  # < 10 chars
            )

    def test_title_too_short_raises(self) -> None:
        with pytest.raises(ValidationError, match="title"):
            KnowledgeContent(
                content_type=ContentType.FACT,
                title="X",  # < 2 chars
                body="This is a valid body with enough characters.",
            )


# ═══════════════════════════════════════════════════════════════════════════════
# AssessmentItem tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestAssessmentItem:
    def test_valid_mcq(self, valid_mcq_item: AssessmentItem) -> None:
        assert valid_mcq_item.item_type == AssessmentItemType.MULTIPLE_CHOICE
        assert valid_mcq_item.correct_answer in valid_mcq_item.options

    def test_valid_true_false(self, valid_tf_item: AssessmentItem) -> None:
        assert valid_tf_item.item_type == AssessmentItemType.TRUE_FALSE
        assert valid_tf_item.correct_answer.lower() in ("true", "false")

    def test_mcq_requires_at_least_two_options(self) -> None:
        with pytest.raises(ValidationError, match="2 options"):
            AssessmentItem(
                code="Q-BAD",
                question="Single option MCQ question text here.",
                item_type=AssessmentItemType.MULTIPLE_CHOICE,
                difficulty=DifficultyLevel.REMEMBER,
                options=["Only one option"],
                correct_answer="Only one option",
                explanation="This item is invalid because MCQ needs at least 2 options.",
            )

    def test_mcq_correct_answer_must_be_in_options(self) -> None:
        with pytest.raises(ValidationError, match="correct_answer"):
            AssessmentItem(
                code="Q-BAD",
                question="Which animal is a mammal?",
                item_type=AssessmentItemType.MULTIPLE_CHOICE,
                difficulty=DifficultyLevel.REMEMBER,
                options=["Lion", "Eagle", "Crocodile", "Tilapia"],
                correct_answer="Elephant",  # not in options
                explanation="Elephant is a mammal, but it is not in the options list.",
            )

    def test_true_false_requires_true_false_options(self) -> None:
        with pytest.raises(ValidationError, match="options"):
            AssessmentItem(
                code="Q-BAD",
                question="This is a true or false question text.",
                item_type=AssessmentItemType.TRUE_FALSE,
                difficulty=DifficultyLevel.REMEMBER,
                options=["Yes", "No"],  # wrong options for T/F
                correct_answer="Yes",
                explanation="Wrong options provided for a true/false item.",
            )

    def test_true_false_invalid_correct_answer_raises(self) -> None:
        with pytest.raises(ValidationError, match="correct_answer"):
            AssessmentItem(
                code="Q-BAD",
                question="Plants make food through photosynthesis.",
                item_type=AssessmentItemType.TRUE_FALSE,
                difficulty=DifficultyLevel.REMEMBER,
                options=["True", "False"],
                correct_answer="Maybe",  # must be True or False
                explanation="The correct answer for a T/F item must be True or False.",
            )

    def test_short_answer_requires_no_options(self) -> None:
        item = AssessmentItem(
            code="Q-SA",
            question="Explain what photosynthesis is in your own words.",
            item_type=AssessmentItemType.SHORT_ANSWER,
            difficulty=DifficultyLevel.UNDERSTAND,
            options=[],
            correct_answer="Photosynthesis is the process by which plants make food using sunlight.",
            explanation="Any response mentioning sunlight, CO2, water, and glucose is acceptable.",
        )
        assert item.item_type == AssessmentItemType.SHORT_ANSWER

    def test_marks_below_minimum_raises(self) -> None:
        with pytest.raises(ValidationError, match="marks"):
            AssessmentItem(
                code="Q-BAD",
                question="A valid question for an assessment item.",
                item_type=AssessmentItemType.SHORT_ANSWER,
                difficulty=DifficultyLevel.REMEMBER,
                options=[],
                correct_answer="A valid answer.",
                explanation="This explanation is long enough.",
                marks=0,  # < 1 minimum
            )

    def test_explanation_too_short_raises(self) -> None:
        with pytest.raises(ValidationError, match="explanation"):
            AssessmentItem(
                code="Q-BAD",
                question="A valid question text for the test item.",
                item_type=AssessmentItemType.SHORT_ANSWER,
                difficulty=DifficultyLevel.REMEMBER,
                options=[],
                correct_answer="Some answer.",
                explanation="No",  # < 5 chars
            )
