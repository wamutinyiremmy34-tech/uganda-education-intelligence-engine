"""
Standalone validation rules for Canonical Knowledge Objects.

These functions are intentionally decoupled from the Pydantic models so they
can be called independently — by the builder factory, by import pipelines,
or by test suites — without constructing a full CKO first.

Each rule follows the same contract:
    def rule_name(target) -> None
    Raises ``ValueError`` with a descriptive message on failure.
    Returns ``None`` on success.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.knowledge.schemas.cko import CanonicalKnowledgeObject
    from app.knowledge.schemas.content import AssessmentItem, KnowledgeContent
    from app.knowledge.schemas.curriculum import Subject, Topic
    from app.knowledge.schemas.metadata import CKOMetadata


# ── Metadata rules ─────────────────────────────────────────────────────────────

_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")


def validate_semver(version: str, field_name: str = "version") -> None:
    """Raise if *version* is not a valid MAJOR.MINOR.PATCH semver string."""
    if not _SEMVER_RE.match(version.strip()):
        raise ValueError(
            f"'{field_name}' must be a semantic version (MAJOR.MINOR.PATCH); "
            f"got '{version}'."
        )


def validate_metadata(metadata: CKOMetadata) -> None:
    """
    Run all metadata-level integrity checks.

    Checks performed
    ----------------
    - version is valid semver
    - schema_version is valid semver
    - updated_at is not before created_at
    - id is non-empty
    """
    validate_semver(metadata.version, "metadata.version")
    validate_semver(metadata.schema_version, "metadata.schema_version")

    if not metadata.id.strip():
        raise ValueError("metadata.id must not be blank.")

    if metadata.updated_at < metadata.created_at:
        raise ValueError(
            f"metadata.updated_at ({metadata.updated_at}) must not be "
            f"earlier than metadata.created_at ({metadata.created_at})."
        )


def validate_curriculum_version_id_shape(metadata: CKOMetadata) -> None:
    """
    If ``metadata.curriculum_version_id`` is set, it must be a non-blank
    string.

    Intentionally does **not** require the field to be set: CKOs created
    before curriculum versioning existed have no value here and must
    continue to validate unchanged (backward compatibility).
    """
    if metadata.curriculum_version_id is not None and not metadata.curriculum_version_id.strip():
        raise ValueError("metadata.curriculum_version_id, if set, must not be blank.")


# ── Topic rules ────────────────────────────────────────────────────────────────

def validate_topic_outcome_codes_unique(topic: Topic) -> None:
    """Raise if any LearningOutcome codes are duplicated within a topic."""
    codes = [lo.code for lo in topic.learning_outcomes]
    seen: set[str] = set()
    duplicates: set[str] = set()
    for code in codes:
        if code in seen:
            duplicates.add(code)
        seen.add(code)
    if duplicates:
        raise ValueError(
            f"Topic '{topic.code}' has duplicate LearningOutcome codes: "
            f"{sorted(duplicates)}."
        )


def validate_prerequisite_codes_not_self_referential(topic: Topic) -> None:
    """Raise if a topic lists itself as its own prerequisite."""
    if topic.code in topic.prerequisite_topic_codes:
        raise ValueError(
            f"Topic '{topic.code}' lists itself in prerequisite_topic_codes."
        )


# ── Subject rules ──────────────────────────────────────────────────────────────

def validate_subject_topic_codes_unique(subject: Subject) -> None:
    """Raise if any Topic codes are duplicated within a subject."""
    codes = [t.code for t in subject.topics]
    seen: set[str] = set()
    duplicates: set[str] = set()
    for code in codes:
        if code in seen:
            duplicates.add(code)
        seen.add(code)
    if duplicates:
        raise ValueError(
            f"Subject '{subject.code}' has duplicate Topic codes: "
            f"{sorted(duplicates)}."
        )


# ── Content rules ──────────────────────────────────────────────────────────────

def validate_knowledge_content_body_not_blank(content: KnowledgeContent) -> None:
    """Raise if the content body is empty or whitespace-only."""
    if not content.body.strip():
        raise ValueError(
            f"KnowledgeContent '{content.title}' has an empty body."
        )


def validate_assessment_item_answer_in_options(item: AssessmentItem) -> None:
    """
    For MCQ items, raise if correct_answer is not one of the options.
    (Mirrors the Pydantic model_validator but usable standalone.)
    """
    from app.knowledge.schemas.enums import AssessmentItemType

    if item.item_type == AssessmentItemType.MULTIPLE_CHOICE:
        if item.correct_answer not in item.options:
            raise ValueError(
                f"AssessmentItem '{item.code}': correct_answer "
                f"'{item.correct_answer}' is not in options {item.options}."
            )


def validate_assessment_item_has_explanation(item: AssessmentItem) -> None:
    """Raise if the explanation field is blank."""
    if not item.explanation.strip():
        raise ValueError(
            f"AssessmentItem '{item.code}' must have a non-empty explanation."
        )


# ── CKO-level cross-field rules ────────────────────────────────────────────────

def validate_cko_assessment_references_topic_outcomes(
    cko: CanonicalKnowledgeObject,
) -> None:
    """
    Raise if any AssessmentItem references a LearningOutcome code that does
    not exist in the CKO's topic.
    """
    valid_codes = {lo.code for lo in cko.topic.learning_outcomes}
    for item in cko.assessment_items:
        unknown = set(item.learning_outcome_codes) - valid_codes
        if unknown:
            raise ValueError(
                f"AssessmentItem '{item.code}' references unknown "
                f"LearningOutcome codes {sorted(unknown)}.  "
                f"Valid codes: {sorted(valid_codes)}."
            )


def validate_cko_has_at_least_one_content_block(
    cko: CanonicalKnowledgeObject,
) -> None:
    """Raise if the CKO carries no knowledge content blocks."""
    if not cko.knowledge_content:
        raise ValueError("A CKO must contain at least one KnowledgeContent block.")


def validate_cko_has_at_least_one_competency(
    cko: CanonicalKnowledgeObject,
) -> None:
    """Raise if the CKO declares no competencies."""
    if not cko.competencies:
        raise ValueError("A CKO must declare at least one Competency.")


def validate_cko_competency_codes_unique(
    cko: CanonicalKnowledgeObject,
) -> None:
    """Raise if Competency codes are duplicated within a CKO."""
    codes = [c.code for c in cko.competencies]
    seen: set[str] = set()
    duplicates: set[str] = set()
    for code in codes:
        if code in seen:
            duplicates.add(code)
        seen.add(code)
    if duplicates:
        raise ValueError(
            f"CKO has duplicate Competency codes: {sorted(duplicates)}."
        )


def validate_cko_assessment_item_codes_unique(
    cko: CanonicalKnowledgeObject,
) -> None:
    """Raise if AssessmentItem codes are duplicated within a CKO."""
    codes = [item.code for item in cko.assessment_items]
    seen: set[str] = set()
    duplicates: set[str] = set()
    for code in codes:
        if code in seen:
            duplicates.add(code)
        seen.add(code)
    if duplicates:
        raise ValueError(
            f"CKO has duplicate AssessmentItem codes: {sorted(duplicates)}."
        )
