"""
Unit tests for the CanonicalKnowledgeObject root model.

Covers:
- Successful CKO creation via direct construction
- Cross-field validation (assessment items reference valid outcome codes)
- Duplicate code detection (competencies, assessment items)
- Convenience properties: cko_id, display_title, to_retrieval_text
- Status lifecycle field
"""

import pytest
from pydantic import ValidationError

from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.schemas.content import AssessmentItem, KnowledgeContent
from app.knowledge.schemas.curriculum import Competency
from app.knowledge.schemas.enums import (
    AssessmentItemType,
    CKOStatus,
    ContentType,
    DifficultyLevel,
)
from app.knowledge.schemas.metadata import CKOMetadata


def _make_cko(
    metadata: CKOMetadata,
    valid_curriculum,
    valid_subject,
    valid_topic,
    valid_competency: Competency,
    valid_knowledge_content: KnowledgeContent,
    assessment_items: list[AssessmentItem] | None = None,
    status: CKOStatus = CKOStatus.DRAFT,
    overall_difficulty: DifficultyLevel = DifficultyLevel.APPLY,
) -> CanonicalKnowledgeObject:
    return CanonicalKnowledgeObject(
        metadata=metadata,
        status=status,
        curriculum=valid_curriculum,
        subject=valid_subject,
        topic=valid_topic,
        competencies=[valid_competency],
        knowledge_content=[valid_knowledge_content],
        assessment_items=assessment_items or [],
        overall_difficulty=overall_difficulty,
    )


class TestCKOCreation:
    def test_valid_cko_created(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        cko = _make_cko(
            valid_metadata, valid_curriculum, valid_subject,
            valid_topic, valid_competency, valid_knowledge_content,
        )
        assert cko.metadata.id == "cko-test-001"
        assert cko.status == CKOStatus.DRAFT
        assert len(cko.knowledge_content) == 1
        assert len(cko.competencies) == 1

    def test_cko_with_assessment_items(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
        valid_mcq_item,
        valid_tf_item,
    ) -> None:
        cko = _make_cko(
            valid_metadata, valid_curriculum, valid_subject,
            valid_topic, valid_competency, valid_knowledge_content,
            assessment_items=[valid_mcq_item, valid_tf_item],
        )
        assert len(cko.assessment_items) == 2

    def test_cko_id_property(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        cko = _make_cko(
            valid_metadata, valid_curriculum, valid_subject,
            valid_topic, valid_competency, valid_knowledge_content,
        )
        assert cko.cko_id == "cko-test-001"

    def test_display_title_format(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        cko = _make_cko(
            valid_metadata, valid_curriculum, valid_subject,
            valid_topic, valid_competency, valid_knowledge_content,
        )
        # "SubjectName | GradeLabel | TopicName"
        assert "Mathematics" in cko.display_title
        assert "P5" in cko.display_title
        assert "Perimeter" in cko.display_title

    def test_to_retrieval_text_contains_topic_and_body(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        cko = _make_cko(
            valid_metadata, valid_curriculum, valid_subject,
            valid_topic, valid_competency, valid_knowledge_content,
        )
        text = cko.to_retrieval_text()
        assert "Perimeter" in text
        assert valid_knowledge_content.body in text

    def test_to_retrieval_text_includes_worked_examples(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
    ) -> None:
        content_with_examples = KnowledgeContent(
            content_type=ContentType.WORKED_EXAMPLE,
            title="Worked Example Block",
            body="This block demonstrates the calculation procedure.",
            worked_examples=["Step 1: Do this. Step 2: Do that. Answer: 42."],
        )
        cko = _make_cko(
            valid_metadata, valid_curriculum, valid_subject,
            valid_topic, valid_competency, content_with_examples,
        )
        text = cko.to_retrieval_text()
        assert "Step 1" in text
        assert "Worked Example" in text

    def test_status_lifecycle_published(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        cko = _make_cko(
            valid_metadata, valid_curriculum, valid_subject,
            valid_topic, valid_competency, valid_knowledge_content,
            status=CKOStatus.PUBLISHED,
        )
        assert cko.status == CKOStatus.PUBLISHED

    def test_related_cko_ids_stored(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        cko = CanonicalKnowledgeObject(
            metadata=valid_metadata,
            curriculum=valid_curriculum,
            subject=valid_subject,
            topic=valid_topic,
            competencies=[valid_competency],
            knowledge_content=[valid_knowledge_content],
            overall_difficulty=DifficultyLevel.APPLY,
            related_cko_ids=["cko-related-001", "cko-related-002"],
        )
        assert len(cko.related_cko_ids) == 2


class TestCKOValidationFailures:
    def test_assessment_item_references_unknown_outcome_code(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        """AssessmentItem with an outcome code not in the topic must fail."""
        bad_item = AssessmentItem(
            code="Q-BAD",
            question="A question that references a non-existent outcome code.",
            item_type=AssessmentItemType.SHORT_ANSWER,
            difficulty=DifficultyLevel.REMEMBER,
            options=[],
            correct_answer="A valid answer for this question.",
            explanation="Explanation for why this answer is correct here.",
            learning_outcome_codes=["LO-GHOST"],  # does not exist in topic
        )
        with pytest.raises(ValidationError, match="LO-GHOST"):
            _make_cko(
                valid_metadata, valid_curriculum, valid_subject,
                valid_topic, valid_competency, valid_knowledge_content,
                assessment_items=[bad_item],
            )

    def test_duplicate_competency_codes_raises(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        with pytest.raises(ValidationError, match="Duplicate"):
            CanonicalKnowledgeObject(
                metadata=valid_metadata,
                curriculum=valid_curriculum,
                subject=valid_subject,
                topic=valid_topic,
                competencies=[valid_competency, valid_competency],  # duplicate code
                knowledge_content=[valid_knowledge_content],
                overall_difficulty=DifficultyLevel.APPLY,
            )

    def test_duplicate_assessment_item_codes_raises(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
        valid_mcq_item,
    ) -> None:
        with pytest.raises(ValidationError, match="Duplicate"):
            CanonicalKnowledgeObject(
                metadata=valid_metadata,
                curriculum=valid_curriculum,
                subject=valid_subject,
                topic=valid_topic,
                competencies=[valid_competency],
                knowledge_content=[valid_knowledge_content],
                assessment_items=[valid_mcq_item, valid_mcq_item],  # duplicate code
                overall_difficulty=DifficultyLevel.APPLY,
            )

    def test_missing_curriculum_raises(
        self,
        valid_metadata,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        with pytest.raises(ValidationError):
            CanonicalKnowledgeObject(  # type: ignore[call-arg]
                metadata=valid_metadata,
                subject=valid_subject,
                topic=valid_topic,
                competencies=[valid_competency],
                knowledge_content=[valid_knowledge_content],
                overall_difficulty=DifficultyLevel.APPLY,
            )

    def test_empty_competencies_raises(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_knowledge_content,
    ) -> None:
        with pytest.raises(ValidationError):
            CanonicalKnowledgeObject(
                metadata=valid_metadata,
                curriculum=valid_curriculum,
                subject=valid_subject,
                topic=valid_topic,
                competencies=[],  # min_length=1
                knowledge_content=[valid_knowledge_content],
                overall_difficulty=DifficultyLevel.APPLY,
            )

    def test_empty_knowledge_content_raises(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
    ) -> None:
        with pytest.raises(ValidationError):
            CanonicalKnowledgeObject(
                metadata=valid_metadata,
                curriculum=valid_curriculum,
                subject=valid_subject,
                topic=valid_topic,
                competencies=[valid_competency],
                knowledge_content=[],  # min_length=1
                overall_difficulty=DifficultyLevel.APPLY,
            )
