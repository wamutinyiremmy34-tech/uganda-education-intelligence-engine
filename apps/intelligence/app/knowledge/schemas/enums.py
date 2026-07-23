"""
Controlled vocabulary enumerations for the Canonical Knowledge Object schema.

All enums use ``StrEnum`` so their values serialise to plain strings in JSON,
making fixtures human-readable and API responses immediately usable without
an extra `.value` call.
"""

from enum import StrEnum


class EducationLevel(StrEnum):
    """
    Ugandan formal education system levels.

    References: Uganda National Curriculum Development Centre (NCDC) structure.
    """

    NURSERY = "nursery"
    PRIMARY = "primary"          # P1 – P7
    LOWER_SECONDARY = "lower_secondary"   # S1 – S4  (O-Level)
    UPPER_SECONDARY = "upper_secondary"   # S5 – S6  (A-Level)
    TERTIARY = "tertiary"
    VOCATIONAL = "vocational"


class SubjectArea(StrEnum):
    """Top-level subject areas present in the Ugandan curriculum."""

    MATHEMATICS = "mathematics"
    ENGLISH = "english"
    SCIENCE = "science"
    SOCIAL_STUDIES = "social_studies"
    ICT = "ict"
    KISWAHILI = "kiswahili"
    RELIGIOUS_EDUCATION = "religious_education"
    PHYSICAL_EDUCATION = "physical_education"
    AGRICULTURE = "agriculture"
    ARTS_AND_CRAFTS = "arts_and_crafts"
    MUSIC = "music"
    HOME_ECONOMICS = "home_economics"
    COMMERCE = "commerce"
    HISTORY = "history"
    GEOGRAPHY = "geography"
    BIOLOGY = "biology"
    CHEMISTRY = "chemistry"
    PHYSICS = "physics"
    OTHER = "other"


class DifficultyLevel(StrEnum):
    """Cognitive difficulty / Bloom's taxonomy band."""

    REMEMBER = "remember"
    UNDERSTAND = "understand"
    APPLY = "apply"
    ANALYSE = "analyse"
    EVALUATE = "evaluate"
    CREATE = "create"


class ContentType(StrEnum):
    """The nature of the knowledge content block."""

    CONCEPT = "concept"
    PROCEDURE = "procedure"
    PRINCIPLE = "principle"
    FACT = "fact"
    EXAMPLE = "example"
    DEFINITION = "definition"
    WORKED_EXAMPLE = "worked_example"
    ANALOGY = "analogy"
    SUMMARY = "summary"


class AssessmentItemType(StrEnum):
    """Item formats supported in the assessment layer."""

    MULTIPLE_CHOICE = "multiple_choice"
    TRUE_FALSE = "true_false"
    SHORT_ANSWER = "short_answer"
    LONG_ANSWER = "long_answer"
    FILL_IN_THE_BLANK = "fill_in_the_blank"
    MATCHING = "matching"
    ORDERING = "ordering"
    DIAGRAM_LABELLING = "diagram_labelling"
    CALCULATION = "calculation"


class CompetencyType(StrEnum):
    """Broad competency categories aligned to the Uganda NCDC framework."""

    KNOWLEDGE = "knowledge"
    SKILL = "skill"
    ATTITUDE = "attitude"
    VALUE = "value"


class CKOStatus(StrEnum):
    """Publication / review lifecycle state of a CKO."""

    DRAFT = "draft"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    PUBLISHED = "published"
    DEPRECATED = "deprecated"


class Language(StrEnum):
    """Languages in which content may be authored."""

    ENGLISH = "en"
    LUGANDA = "lg"
    KISWAHILI = "sw"
    RUNYANKORE = "nyn"
    ACHOLI = "ach"
    LUGBARA = "lgg"
