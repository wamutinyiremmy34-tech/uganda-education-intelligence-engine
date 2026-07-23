"""
Tests proving the domain layer's re-exports are genuinely the same objects
as their canonical source — not accidental duplicate definitions that
happen to look alike.
"""

from __future__ import annotations

from app.domain.assessment import AssessmentItem, AssessmentItemType
from app.domain.competency import Competency, CompetencyType
from app.domain.curriculum import Curriculum, LearningOutcome, Subject, Topic
from app.domain.education_levels import EducationLevel, EducationLevelInfo
from app.domain.question_types import QuestionType
from app.domain.subjects import SubjectArea
from app.knowledge.schemas import content as knowledge_content
from app.knowledge.schemas import curriculum as knowledge_curriculum
from app.knowledge.schemas import enums as knowledge_enums


class TestReExportsAreIdentical:
    def test_subject_area_is_the_same_enum(self) -> None:
        assert SubjectArea is knowledge_enums.SubjectArea

    def test_education_level_is_the_same_enum(self) -> None:
        assert EducationLevel is knowledge_enums.EducationLevel

    def test_education_level_info_is_the_same_model(self) -> None:
        assert EducationLevelInfo is knowledge_curriculum.EducationLevelInfo

    def test_competency_type_is_the_same_enum(self) -> None:
        assert CompetencyType is knowledge_enums.CompetencyType

    def test_competency_is_the_same_model(self) -> None:
        assert Competency is knowledge_curriculum.Competency

    def test_curriculum_models_are_the_same(self) -> None:
        assert Curriculum is knowledge_curriculum.Curriculum
        assert Subject is knowledge_curriculum.Subject
        assert Topic is knowledge_curriculum.Topic
        assert LearningOutcome is knowledge_curriculum.LearningOutcome

    def test_assessment_item_is_the_same_model(self) -> None:
        assert AssessmentItem is knowledge_content.AssessmentItem

    def test_assessment_item_type_is_the_same_enum(self) -> None:
        assert AssessmentItemType is knowledge_enums.AssessmentItemType

    def test_question_type_is_an_alias_of_assessment_item_type(self) -> None:
        assert QuestionType is AssessmentItemType
