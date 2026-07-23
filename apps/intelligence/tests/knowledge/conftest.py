"""
Shared pytest fixtures for knowledge layer tests.

All fixtures return fully-valid objects so individual test functions only
need to mutate the one field they are testing, keeping tests minimal and
their intent obvious.
"""

from pathlib import Path

import pytest

from app.knowledge.schemas.content import AssessmentItem, KnowledgeContent
from app.knowledge.schemas.curriculum import (
    Competency,
    Curriculum,
    EducationLevelInfo,
    LearningOutcome,
    Subject,
    Topic,
)
from app.knowledge.schemas.enums import (
    AssessmentItemType,
    CompetencyType,
    ContentType,
    DifficultyLevel,
    EducationLevel,
    SubjectArea,
)
from app.knowledge.schemas.metadata import CKOMetadata

# ── Path to sample fixtures ────────────────────────────────────────────────────

SAMPLES_DIR = (
    Path(__file__).parent.parent.parent
    / "app" / "knowledge" / "objects" / "samples"
)

# ── Primitive building blocks ──────────────────────────────────────────────────

@pytest.fixture()
def valid_curriculum() -> Curriculum:
    return Curriculum(
        code="UG-PRI-2018",
        name="Uganda Primary School Curriculum",
        authority="Uganda NCDC",
        year=2018,
        country="Uganda",
        description="Primary curriculum covering P1-P7.",
    )


@pytest.fixture()
def valid_learning_outcome() -> LearningOutcome:
    return LearningOutcome(
        code="LO-001",
        statement="Calculate the perimeter of a rectangle given its dimensions.",
        bloom_level=DifficultyLevel.APPLY,
        competency_codes=["MTH-P5-C1"],
    )


@pytest.fixture()
def second_learning_outcome() -> LearningOutcome:
    return LearningOutcome(
        code="LO-002",
        statement="Identify and name common two-dimensional shapes.",
        bloom_level=DifficultyLevel.REMEMBER,
        competency_codes=["MTH-P5-C1"],
    )


@pytest.fixture()
def valid_topic(valid_learning_outcome: LearningOutcome) -> Topic:
    return Topic(
        code="T-001",
        name="Perimeter and Area",
        description="Calculating perimeter and area of common 2D shapes.",
        difficulty=DifficultyLevel.APPLY,
        estimated_hours=5.0,
        learning_outcomes=[valid_learning_outcome],
        prerequisite_topic_codes=[],
    )


@pytest.fixture()
def valid_education_level() -> EducationLevelInfo:
    return EducationLevelInfo(
        level=EducationLevel.PRIMARY,
        grade_or_year="P5",
        age_range="11-12",
        term="Term 2",
    )


@pytest.fixture()
def valid_subject(
    valid_education_level: EducationLevelInfo,
    valid_topic: Topic,
) -> Subject:
    return Subject(
        code="MTH-P5",
        name="Mathematics — Primary Five",
        subject_area=SubjectArea.MATHEMATICS,
        education_level=valid_education_level,
        description="P5 Mathematics covering fractions, geometry, and measurement.",
        topics=[valid_topic],
    )


@pytest.fixture()
def valid_competency() -> Competency:
    return Competency(
        code="MTH-P5-C1",
        description="Apply geometric formulas to solve real-world measurement problems.",
        competency_type=CompetencyType.SKILL,
        bloom_level=DifficultyLevel.APPLY,
    )


@pytest.fixture()
def valid_knowledge_content() -> KnowledgeContent:
    return KnowledgeContent(
        content_type=ContentType.CONCEPT,
        title="Understanding Perimeter",
        body=(
            "The **perimeter** of a shape is the total distance around its boundary. "
            "For a rectangle with length L and width W, perimeter = 2(L + W)."
        ),
        key_terms=["perimeter", "boundary", "rectangle"],
        prerequisite_knowledge=["Addition and multiplication of whole numbers"],
    )


@pytest.fixture()
def valid_mcq_item() -> AssessmentItem:
    return AssessmentItem(
        code="Q-001",
        question="What is the perimeter of a rectangle 5 cm long and 3 cm wide?",
        item_type=AssessmentItemType.MULTIPLE_CHOICE,
        difficulty=DifficultyLevel.APPLY,
        options=["8 cm", "15 cm", "16 cm", "10 cm"],
        correct_answer="16 cm",
        explanation="Perimeter = 2(L + W) = 2(5 + 3) = 2 × 8 = 16 cm.",
        marks=2,
        learning_outcome_codes=["LO-001"],
        hints=["Use the formula: Perimeter = 2 × (length + width)"],
    )


@pytest.fixture()
def valid_tf_item() -> AssessmentItem:
    return AssessmentItem(
        code="Q-002",
        question="The perimeter of a square with side 4 cm is 16 cm.",
        item_type=AssessmentItemType.TRUE_FALSE,
        difficulty=DifficultyLevel.APPLY,
        options=["True", "False"],
        correct_answer="True",
        explanation="Perimeter of square = 4 × side = 4 × 4 = 16 cm. ✓",
        marks=1,
        learning_outcome_codes=["LO-001"],
    )


@pytest.fixture()
def valid_metadata() -> CKOMetadata:
    return CKOMetadata(
        id="cko-test-001",
        version="1.0.0",
        schema_version="1.0.0",
        created_by="test-suite",
        tags=["mathematics", "geometry"],
    )
