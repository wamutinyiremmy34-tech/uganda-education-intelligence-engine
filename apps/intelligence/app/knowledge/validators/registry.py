"""
CKO Validation Registry.

Provides ``CKOValidator`` — a composable runner that applies all registered
rules to a ``CanonicalKnowledgeObject`` in a single call and collects every
violation before raising, so callers receive the full error list at once
rather than failing on the first problem.

Usage::

    from app.knowledge.validators.registry import CKOValidator

    errors = CKOValidator.validate(cko)          # returns list[str]
    CKOValidator.validate_or_raise(cko)          # raises ValueError on any error
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.knowledge.schemas.cko import CanonicalKnowledgeObject

from app.knowledge.validators import rules

# ── Rule type alias ────────────────────────────────────────────────────────────

CKORule = Callable[["CanonicalKnowledgeObject"], None]


def _validate_all_content_blocks_not_blank(cko: "CanonicalKnowledgeObject") -> None:
    for block in cko.knowledge_content:
        rules.validate_knowledge_content_body_not_blank(block)


def _validate_all_assessment_answers_in_options(cko: "CanonicalKnowledgeObject") -> None:
    for item in cko.assessment_items:
        rules.validate_assessment_item_answer_in_options(item)


def _validate_all_assessment_items_have_explanation(cko: "CanonicalKnowledgeObject") -> None:
    for item in cko.assessment_items:
        rules.validate_assessment_item_has_explanation(item)


class CKOValidator:
    """
    Stateless validator that runs all registered CKO-level rules.

    The rule list is a class-level constant so that it is easy to audit,
    extend, or override in tests.  Individual rules live in ``rules.py``
    and follow the same contract (raise ``ValueError`` on failure).
    """

    _RULES: list[CKORule] = [
        # — metadata ─────────────────────────────────────────────────────────
        lambda cko: rules.validate_metadata(cko.metadata),
        lambda cko: rules.validate_curriculum_version_id_shape(cko.metadata),

        # — structure ─────────────────────────────────────────────────────────
        lambda cko: rules.validate_cko_has_at_least_one_content_block(cko),
        lambda cko: rules.validate_cko_has_at_least_one_competency(cko),
        lambda cko: rules.validate_cko_competency_codes_unique(cko),
        lambda cko: rules.validate_cko_assessment_item_codes_unique(cko),

        # — cross-field ───────────────────────────────────────────────────────
        lambda cko: rules.validate_cko_assessment_references_topic_outcomes(cko),

        # — subject / topic ───────────────────────────────────────────────────
        lambda cko: rules.validate_subject_topic_codes_unique(cko.subject),
        lambda cko: rules.validate_topic_outcome_codes_unique(cko.topic),
        lambda cko: rules.validate_prerequisite_codes_not_self_referential(cko.topic),

        # — content blocks ────────────────────────────────────────────────────
        _validate_all_content_blocks_not_blank,

        # — assessment items ──────────────────────────────────────────────────
        _validate_all_assessment_answers_in_options,
        _validate_all_assessment_items_have_explanation,
    ]

    @classmethod
    def validate(cls, cko: CanonicalKnowledgeObject) -> list[str]:
        """
        Run all rules and return a list of violation messages.

        Returns an empty list when the CKO is fully valid.
        Does **not** raise — collect and decide what to do with violations
        in the calling layer.
        """
        errors: list[str] = []
        for rule in cls._RULES:
            try:
                rule(cko)
            except ValueError as exc:
                errors.append(str(exc))
        return errors

    @classmethod
    def validate_or_raise(cls, cko: CanonicalKnowledgeObject) -> None:
        """
        Run all rules and raise ``ValueError`` if any violations are found.

        The exception message contains all violations joined by newlines so
        the caller can surface the complete picture in one shot.
        """
        errors = cls.validate(cko)
        if errors:
            bullet_list = "\n".join(f"  • {e}" for e in errors)
            raise ValueError(
                f"CKO '{cko.metadata.id}' failed validation "
                f"({len(errors)} error(s)):\n{bullet_list}"
            )
