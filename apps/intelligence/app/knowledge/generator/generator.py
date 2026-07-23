"""
CKOGenerator — converts an ``IntermediateDocument`` into validated
``CanonicalKnowledgeObject`` instances.

This is purely deterministic orchestration: no LLM calls, no embeddings, no
vector store access. Field derivation lives in ``mapper.py``; structural and
cross-object validation lives in ``validator.py``. This module wires the two
together and defines the document-level preconditions that make generation
possible at all.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from pydantic import ValidationError

from app.knowledge.generator.mapper import CKOFieldMapper, TopicBlock
from app.knowledge.generator.validator import GenerationValidator
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.pipeline.models import EducationLevelHint, SubjectHint
from app.pipeline.transformers.intermediate import IntermediateDocument
from app.utils.logging import get_logger

logger = get_logger(__name__)

GENERATOR_VERSION = "1.0.0"


@dataclass(frozen=True)
class CKOGenerationOutcome:
    """Result of attempting to generate one CKO from one topic block."""

    topic_title: str
    cko: CanonicalKnowledgeObject | None
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def is_successful(self) -> bool:
        return self.cko is not None and not self.errors


@dataclass(frozen=True)
class DocumentGenerationResult:
    """Result of generating zero or more CKOs from one ``IntermediateDocument``."""

    source_path: str
    outcomes: list[CKOGenerationOutcome] = field(default_factory=list)
    document_errors: list[str] = field(default_factory=list)

    @property
    def ckos(self) -> list[CanonicalKnowledgeObject]:
        """All successfully generated, validated CKOs."""
        return [outcome.cko for outcome in self.outcomes if outcome.cko is not None]

    @property
    def is_successful(self) -> bool:
        """True only when every topic block produced a valid CKO."""
        return (
            not self.document_errors
            and bool(self.outcomes)
            and all(outcome.is_successful for outcome in self.outcomes)
        )


class CKOGenerator:
    """
    Deterministically converts an ``IntermediateDocument`` into one or more
    validated ``CanonicalKnowledgeObject`` instances.

    A single document may yield multiple CKOs — one per detected topic. The
    mapper and validator collaborators are injected so tests can substitute
    stubs and so the mapping strategy can evolve independently of this
    orchestration class.
    """

    def __init__(
        self,
        mapper: CKOFieldMapper | None = None,
        validator: GenerationValidator | None = None,
        version: str = GENERATOR_VERSION,
    ) -> None:
        self._mapper = mapper or CKOFieldMapper()
        self._validator = validator or GenerationValidator()
        self._version = version

    def generate(self, document: IntermediateDocument) -> DocumentGenerationResult:
        """
        Generate all CKOs derivable from *document*.

        Never raises. Document-level preconditions (unknown curriculum
        metadata, empty content) short-circuit generation entirely via
        ``document_errors``. Per-topic failures are reported individually in
        ``outcomes`` so one bad topic in a multi-topic document does not
        prevent the others from succeeding.
        """
        document_errors = self._check_preconditions(document)
        if document_errors:
            logger.warning(
                "cko_generator.rejected",
                source=document.source.source_path,
                errors=document_errors,
            )
            return DocumentGenerationResult(
                source_path=document.source.source_path,
                document_errors=document_errors,
            )

        blocks = self._mapper.split_into_topic_blocks(document)
        outcomes = [self._generate_one(document, block) for block in blocks]

        logger.info(
            "cko_generator.complete",
            source=document.source.source_path,
            topic_blocks=len(blocks),
            successful=sum(1 for outcome in outcomes if outcome.is_successful),
        )
        return DocumentGenerationResult(
            source_path=document.source.source_path,
            outcomes=outcomes,
        )

    # ── Preconditions ────────────────────────────────────────────────────

    def _check_preconditions(self, document: IntermediateDocument) -> list[str]:
        """
        Document-level checks that must pass before any CKO can be attempted.

        These catch the two "cannot generate at all" cases distinctly:
        missing curriculum metadata (education level / subject not detected)
        versus a structurally empty document (no content to work with).
        """
        errors: list[str] = []

        if document.education_level == EducationLevelHint.UNKNOWN:
            errors.append(
                "Cannot generate CKOs: document education_level is UNKNOWN "
                "(missing curriculum metadata)."
            )
        if document.subject == SubjectHint.UNKNOWN:
            errors.append(
                "Cannot generate CKOs: document subject is UNKNOWN "
                "(missing curriculum metadata)."
            )
        if not document.sections or not document.cleaned_text.strip():
            errors.append(
                "Cannot generate CKOs: document has no extractable content "
                "(no sections and/or empty cleaned text)."
            )
        return errors

    # ── Per-topic generation ─────────────────────────────────────────────

    def _generate_one(
        self, document: IntermediateDocument, block: TopicBlock
    ) -> CKOGenerationOutcome:
        warnings: list[str] = []
        try:
            education_level_info = self._mapper.map_education_level_info(document)
            curriculum = self._mapper.map_curriculum(document)
            topic, topic_warnings = self._mapper.map_topic(block)
            warnings.extend(topic_warnings)
            subject = self._mapper.map_subject(document, education_level_info, topic)
            content_blocks, content_warnings = self._mapper.map_knowledge_content(block)
            warnings.extend(content_warnings)
            assessment_items, assessment_warnings = self._mapper.map_assessment_items(
                block, topic
            )
            warnings.extend(assessment_warnings)
            competencies = self._mapper.derive_competencies(topic, subject.code)
            metadata = self._mapper.map_metadata(document, block, self._version)
        except (ValidationError, ValueError) as exc:
            return CKOGenerationOutcome(
                topic_title=block.title,
                cko=None,
                errors=[str(exc)],
                warnings=warnings,
            )

        if not content_blocks:
            return CKOGenerationOutcome(
                topic_title=topic.name,
                cko=None,
                errors=[f"Topic '{topic.name}' has no extractable knowledge content."],
                warnings=warnings,
            )

        outcome = self._validator.build_and_validate(
            metadata=metadata,
            curriculum=curriculum,
            subject=subject,
            topic=topic,
            competencies=competencies,
            knowledge_content=content_blocks,
            assessment_items=assessment_items,
            overall_difficulty=topic.difficulty,
        )
        return CKOGenerationOutcome(
            topic_title=topic.name,
            cko=outcome.cko,
            errors=outcome.errors,
            warnings=warnings,
        )
