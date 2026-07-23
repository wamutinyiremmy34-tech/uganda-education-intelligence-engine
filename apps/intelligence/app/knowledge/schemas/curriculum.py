"""
Curriculum, Subject, EducationLevelInfo, Topic, LearningOutcome, and Competency models.

These models form the structural spine of the Canonical Knowledge Object —
they capture *where* a piece of knowledge sits in the Ugandan educational
system without encoding the knowledge content itself.
"""

from pydantic import BaseModel, Field, field_validator

from app.knowledge.schemas.enums import (
    CompetencyType,
    DifficultyLevel,
    EducationLevel,
    SubjectArea,
)

# ── Competency ─────────────────────────────────────────────────────────────────


class Competency(BaseModel):
    """
    A measurable skill, knowledge state, attitude, or value that a learner
    should demonstrate after engaging with this knowledge object.
    """

    model_config = {"frozen": True, "str_strip_whitespace": True}

    code: str = Field(
        ...,
        min_length=1,
        max_length=32,
        description="Short identifier, e.g. 'MTH-P5-C1'.",
    )
    description: str = Field(
        ...,
        min_length=5,
        max_length=500,
        description="Plain-language description of the competency.",
    )
    competency_type: CompetencyType = Field(
        default=CompetencyType.KNOWLEDGE,
        description="Broad category: knowledge / skill / attitude / value.",
    )
    bloom_level: DifficultyLevel = Field(
        default=DifficultyLevel.UNDERSTAND,
        description="Bloom's taxonomy level this competency targets.",
    )


# ── Learning Outcome ───────────────────────────────────────────────────────────


class LearningOutcome(BaseModel):
    """
    A specific, observable result a learner should achieve.

    Learning outcomes are written in action-verb form (e.g.
    "Calculate the area of a rectangle given its length and width.")
    and are directly testable by assessment items.
    """

    model_config = {"frozen": True, "str_strip_whitespace": True}

    code: str = Field(
        ...,
        min_length=1,
        max_length=32,
        description="Unique code within the parent topic, e.g. 'LO-001'.",
    )
    statement: str = Field(
        ...,
        min_length=10,
        max_length=1000,
        description="Action-verb outcome statement.",
    )
    bloom_level: DifficultyLevel = Field(
        ...,
        description="Bloom's taxonomy level this outcome targets.",
    )
    competency_codes: list[str] = Field(
        default_factory=list,
        description="Codes of the Competencies this outcome contributes to.",
    )


# ── Topic ──────────────────────────────────────────────────────────────────────


class Topic(BaseModel):
    """
    A coherent instructional unit within a Subject at a given Education Level.

    A Topic groups related knowledge content and owns one or more
    LearningOutcomes.  It maps to what a teacher would cover in a lesson
    sequence or what a textbook chapter addresses.
    """

    model_config = {"frozen": True, "str_strip_whitespace": True}

    code: str = Field(
        ...,
        min_length=1,
        max_length=32,
        description="Unique topic code within the subject, e.g. 'T-003'.",
    )
    name: str = Field(
        ...,
        min_length=2,
        max_length=200,
        description="Human-readable topic name.",
    )
    description: str = Field(
        ...,
        min_length=5,
        max_length=2000,
        description="Brief description of what this topic covers.",
    )
    difficulty: DifficultyLevel = Field(
        default=DifficultyLevel.UNDERSTAND,
        description="Overall cognitive demand of this topic.",
    )
    estimated_hours: float | None = Field(
        default=None,
        ge=0.25,
        le=200.0,
        description="Estimated instructional hours needed to cover this topic.",
    )
    learning_outcomes: list[LearningOutcome] = Field(
        default_factory=list,
        description="Ordered list of learning outcomes for this topic.",
        min_length=0,
    )
    prerequisite_topic_codes: list[str] = Field(
        default_factory=list,
        description="Codes of Topics that learners should master before this one.",
    )

    @field_validator("learning_outcomes", mode="after")
    @classmethod
    def _unique_outcome_codes(cls, v: list[LearningOutcome]) -> list[LearningOutcome]:
        codes = [lo.code for lo in v]
        if len(codes) != len(set(codes)):
            duplicates = {c for c in codes if codes.count(c) > 1}
            raise ValueError(
                f"Duplicate LearningOutcome codes within topic: {duplicates}"
            )
        return v


# ── Education Level Info ───────────────────────────────────────────────────────


class EducationLevelInfo(BaseModel):
    """
    Situates a Subject within a specific Education Level and grade band.
    """

    model_config = {"frozen": True, "str_strip_whitespace": True}

    level: EducationLevel = Field(
        ...,
        description="Formal education level.",
    )
    grade_or_year: str = Field(
        ...,
        min_length=1,
        max_length=20,
        description="Grade or year label, e.g. 'P5', 'S2', 'Year 1'.",
    )
    age_range: str | None = Field(
        default=None,
        max_length=20,
        description="Typical learner age range, e.g. '10–11'.",
    )
    term: str | None = Field(
        default=None,
        max_length=20,
        description="School term label, e.g. 'Term 1', 'Semester 2'.",
    )


# ── Subject ────────────────────────────────────────────────────────────────────


class Subject(BaseModel):
    """
    An academic subject within the Ugandan curriculum.

    Binds a ``SubjectArea`` to an ``EducationLevelInfo`` and carries the
    list of Topics that collectively constitute the syllabus at that level.
    """

    model_config = {"frozen": True, "str_strip_whitespace": True}

    code: str = Field(
        ...,
        min_length=1,
        max_length=32,
        description="Subject code, e.g. 'MTH-P5'.",
    )
    name: str = Field(
        ...,
        min_length=2,
        max_length=200,
        description="Full subject name as it appears on the curriculum.",
    )
    subject_area: SubjectArea = Field(
        ...,
        description="Top-level subject classification.",
    )
    education_level: EducationLevelInfo = Field(
        ...,
        description="Education level and grade band for this subject.",
    )
    description: str = Field(
        ...,
        min_length=10,
        max_length=2000,
        description="Curriculum rationale and scope for this subject.",
    )
    topics: list[Topic] = Field(
        default_factory=list,
        description="Ordered list of topics in the syllabus.",
    )

    @field_validator("topics", mode="after")
    @classmethod
    def _unique_topic_codes(cls, v: list[Topic]) -> list[Topic]:
        codes = [t.code for t in v]
        if len(codes) != len(set(codes)):
            duplicates = {c for c in codes if codes.count(c) > 1}
            raise ValueError(
                f"Duplicate Topic codes within subject: {duplicates}"
            )
        return v


# ── Curriculum ─────────────────────────────────────────────────────────────────


class Curriculum(BaseModel):
    """
    Top-level curriculum descriptor.

    References the national curriculum document and provides the institutional
    context within which all CKOs are situated.
    """

    model_config = {"frozen": True, "str_strip_whitespace": True}

    code: str = Field(
        ...,
        min_length=1,
        max_length=32,
        description="Curriculum code, e.g. 'UG-PRI-2018'.",
    )
    name: str = Field(
        ...,
        min_length=2,
        max_length=300,
        description="Official curriculum title.",
    )
    authority: str = Field(
        ...,
        min_length=2,
        max_length=200,
        description="Issuing authority, e.g. 'Uganda NCDC'.",
    )
    year: int = Field(
        ...,
        ge=1960,
        le=2100,
        description="Year the curriculum was published or last revised.",
    )
    country: str = Field(
        default="Uganda",
        min_length=2,
        max_length=100,
    )
    description: str | None = Field(
        default=None,
        max_length=2000,
        description="Summary of the curriculum's aims and scope.",
    )
