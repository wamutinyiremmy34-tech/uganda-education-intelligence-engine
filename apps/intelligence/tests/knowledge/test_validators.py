"""
Unit tests for knowledge/validators/.

Covers:
- Individual rule functions in rules.py
- CKOValidator.validate() returns list[str]
- CKOValidator.validate_or_raise() raises with full error list
- Valid CKO produces zero violations
"""

from datetime import UTC, datetime, timedelta

import pytest

from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.schemas.content import AssessmentItem, KnowledgeContent
from app.knowledge.schemas.curriculum import (
    LearningOutcome,
    Topic,
)
from app.knowledge.schemas.enums import (
    AssessmentItemType,
    ContentType,
    DifficultyLevel,
)
from app.knowledge.schemas.metadata import CKOMetadata
from app.knowledge.validators import rules
from app.knowledge.validators.registry import CKOValidator

# ═══════════════════════════════════════════════════════════════════════════════
# rules.validate_semver
# ═══════════════════════════════════════════════════════════════════════════════

class TestValidateSemver:
    def test_valid_versions(self) -> None:
        for v in ("1.0.0", "0.0.1", "10.20.30", "2.11.0"):
            rules.validate_semver(v)  # must not raise

    def test_invalid_versions_raise(self) -> None:
        for bad in ("1", "1.0", "v1.0.0", "1.0.0-beta", "not-a-version", ""):
            with pytest.raises(ValueError, match="semantic version"):
                rules.validate_semver(bad)


# ═══════════════════════════════════════════════════════════════════════════════
# rules.validate_metadata
# ═══════════════════════════════════════════════════════════════════════════════

class TestValidateMetadata:
    def test_valid_metadata_passes(self, valid_metadata: CKOMetadata) -> None:
        rules.validate_metadata(valid_metadata)  # must not raise

    def test_bad_version_raises(self) -> None:
        m = CKOMetadata()
        object.__setattr__(m, "version", "bad-version")
        with pytest.raises(ValueError, match="semantic version"):
            rules.validate_metadata(m)

    def test_updated_before_created_raises(self) -> None:
        now = datetime.now(tz=UTC)
        # Bypass Pydantic model validator by constructing with model_construct
        m = CKOMetadata.model_construct(
            id="cko-test",
            version="1.0.0",
            schema_version="1.0.0",
            created_at=now,
            updated_at=now - timedelta(hours=2),
            created_by="tester",
            tags=[],
            extra={},
            language="en",
            is_verified=False,
        )
        with pytest.raises(ValueError, match="updated_at"):
            rules.validate_metadata(m)


# ═══════════════════════════════════════════════════════════════════════════════
# rules — topic rules
# ═══════════════════════════════════════════════════════════════════════════════

class TestTopicRules:
    def test_unique_outcomes_passes(self, valid_topic: Topic) -> None:
        rules.validate_topic_outcome_codes_unique(valid_topic)  # no raise

    def test_duplicate_outcome_codes_detected(self) -> None:
        lo = LearningOutcome(
            code="LO-001",
            statement="A valid learning outcome statement for this test.",
            bloom_level=DifficultyLevel.REMEMBER,
        )
        # Bypass Pydantic's own validator using model_construct
        topic = Topic.model_construct(
            code="T-X",
            name="Test Topic",
            description="Topic for rule testing.",
            difficulty=DifficultyLevel.REMEMBER,
            learning_outcomes=[lo, lo],
            prerequisite_topic_codes=[],
        )
        with pytest.raises(ValueError, match="duplicate"):
            rules.validate_topic_outcome_codes_unique(topic)

    def test_self_referential_prerequisite_detected(self) -> None:
        lo = LearningOutcome(
            code="LO-001",
            statement="Outcome for self-referential prerequisite test.",
            bloom_level=DifficultyLevel.REMEMBER,
        )
        topic = Topic.model_construct(
            code="T-SELF",
            name="Self-Referential Topic",
            description="This topic incorrectly lists itself.",
            difficulty=DifficultyLevel.REMEMBER,
            learning_outcomes=[lo],
            prerequisite_topic_codes=["T-SELF"],  # self-reference
        )
        with pytest.raises(ValueError, match="itself"):
            rules.validate_prerequisite_codes_not_self_referential(topic)


# ═══════════════════════════════════════════════════════════════════════════════
# rules — content rules
# ═══════════════════════════════════════════════════════════════════════════════

class TestContentRules:
    def test_non_blank_body_passes(
        self, valid_knowledge_content: KnowledgeContent
    ) -> None:
        rules.validate_knowledge_content_body_not_blank(valid_knowledge_content)

    def test_blank_body_raises(self) -> None:
        kc = KnowledgeContent.model_construct(
            content_type=ContentType.CONCEPT,
            title="Blank Body Block",
            body="   ",  # whitespace only
            worked_examples=[],
            key_terms=[],
            prerequisite_knowledge=[],
            media_references=[],
        )
        with pytest.raises(ValueError, match="empty body"):
            rules.validate_knowledge_content_body_not_blank(kc)

    def test_mcq_answer_in_options_passes(
        self, valid_mcq_item: AssessmentItem
    ) -> None:
        rules.validate_assessment_item_answer_in_options(valid_mcq_item)

    def test_mcq_answer_not_in_options_raises(self) -> None:
        item = AssessmentItem.model_construct(
            code="Q-TEST",
            question="Which is correct?",
            item_type=AssessmentItemType.MULTIPLE_CHOICE,
            difficulty=DifficultyLevel.REMEMBER,
            options=["A", "B", "C"],
            correct_answer="D",  # not in options
            explanation="Explanation for this test item.",
            marks=1,
            learning_outcome_codes=[],
            hints=[],
        )
        with pytest.raises(ValueError, match="not in options"):
            rules.validate_assessment_item_answer_in_options(item)

    def test_explanation_present_passes(
        self, valid_mcq_item: AssessmentItem
    ) -> None:
        rules.validate_assessment_item_has_explanation(valid_mcq_item)


# ═══════════════════════════════════════════════════════════════════════════════
# CKOValidator — registry behaviour
# ═══════════════════════════════════════════════════════════════════════════════

class TestCKOValidator:
    def _build_valid_cko(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> CanonicalKnowledgeObject:
        return CanonicalKnowledgeObject(
            metadata=valid_metadata,
            curriculum=valid_curriculum,
            subject=valid_subject,
            topic=valid_topic,
            competencies=[valid_competency],
            knowledge_content=[valid_knowledge_content],
            overall_difficulty=DifficultyLevel.APPLY,
        )

    def test_valid_cko_returns_no_errors(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        cko = self._build_valid_cko(
            valid_metadata, valid_curriculum, valid_subject,
            valid_topic, valid_competency, valid_knowledge_content,
        )
        errors = CKOValidator.validate(cko)
        assert errors == [], f"Expected no errors but got: {errors}"

    def test_validate_or_raise_does_not_raise_for_valid_cko(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        cko = self._build_valid_cko(
            valid_metadata, valid_curriculum, valid_subject,
            valid_topic, valid_competency, valid_knowledge_content,
        )
        CKOValidator.validate_or_raise(cko)  # must not raise

    def test_validate_collects_all_errors(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        """
        Inject two rule violations simultaneously and confirm both appear
        in the error list (i.e. the registry does NOT stop on first error).
        """
        cko = self._build_valid_cko(
            valid_metadata, valid_curriculum, valid_subject,
            valid_topic, valid_competency, valid_knowledge_content,
        )

        # Inject: blank content body + bad metadata version via model_construct
        bad_content = KnowledgeContent.model_construct(
            content_type=ContentType.CONCEPT,
            title="Bad Content Block",
            body="   ",  # blank — triggers rule
            worked_examples=[],
            key_terms=[],
            prerequisite_knowledge=[],
            media_references=[],
        )
        bad_metadata = CKOMetadata.model_construct(
            id="cko-test",
            version="INVALID",  # triggers semver rule
            schema_version="1.0.0",
            created_at=cko.metadata.created_at,
            updated_at=cko.metadata.updated_at,
            created_by="tester",
            tags=[],
            extra={},
            language="en",
            is_verified=False,
            source=None,
            source_page=None,
            curriculum_code=None,
        )
        # Use model_construct to bypass Pydantic validators on CKO itself
        broken_cko = CanonicalKnowledgeObject.model_construct(
            metadata=bad_metadata,
            status=cko.status,
            curriculum=cko.curriculum,
            subject=cko.subject,
            topic=cko.topic,
            competencies=cko.competencies,
            knowledge_content=[bad_content],
            assessment_items=[],
            overall_difficulty=cko.overall_difficulty,
            related_cko_ids=[],
        )
        errors = CKOValidator.validate(broken_cko)
        # Both violations must be present — registry collects all
        assert len(errors) >= 2
        assert any("semantic version" in e for e in errors)
        assert any("empty body" in e for e in errors)

    def test_validate_or_raise_includes_all_errors_in_message(
        self,
        valid_metadata,
        valid_curriculum,
        valid_subject,
        valid_topic,
        valid_competency,
        valid_knowledge_content,
    ) -> None:
        bad_metadata = CKOMetadata.model_construct(
            id="cko-test",
            version="BAD",
            schema_version="1.0.0",
            created_at=valid_metadata.created_at,
            updated_at=valid_metadata.updated_at,
            created_by="tester",
            tags=[],
            extra={},
            language="en",
            is_verified=False,
            source=None,
            source_page=None,
            curriculum_code=None,
        )
        broken_cko = CanonicalKnowledgeObject.model_construct(
            metadata=bad_metadata,
            status=valid_metadata,
            curriculum=valid_curriculum,
            subject=valid_subject,
            topic=valid_topic,
            competencies=[valid_competency],
            knowledge_content=[valid_knowledge_content],
            assessment_items=[],
            overall_difficulty=DifficultyLevel.APPLY,
            related_cko_ids=[],
        )
        with pytest.raises(ValueError) as exc_info:
            CKOValidator.validate_or_raise(broken_cko)
        message = str(exc_info.value)
        assert "error" in message.lower()
        assert "•" in message  # bullet points present
