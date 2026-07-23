"""
Canonical Knowledge Object (CKO) — the root schema.

A CKO is the single authoritative, self-contained representation of one
coherent piece of educational knowledge within the UEIE platform.  It
binds together:

  - Curriculum context  (where it sits in the Ugandan syllabus)
  - Knowledge content   (the explanatory body)
  - Assessment items    (testable questions)
  - Metadata            (provenance, versioning, lifecycle)

Every other layer of the platform — tutoring, RAG, assessment generation —
reads from and writes to the CKO schema, making it the single source of
truth for educational knowledge.
"""

from pydantic import BaseModel, Field, field_validator, model_validator

from app.knowledge.schemas.content import AssessmentItem, KnowledgeContent
from app.knowledge.schemas.curriculum import (
    Competency,
    Curriculum,
    Subject,
    Topic,
)
from app.knowledge.schemas.enums import CKOStatus, DifficultyLevel
from app.knowledge.schemas.metadata import CKOMetadata


class CanonicalKnowledgeObject(BaseModel):
    """
    The root knowledge record in the UEIE platform.

    Design principles
    -----------------
    - **Atomic**: each CKO covers one coherent topic or concept.
    - **Self-contained**: a CKO can be understood without loading sibling
      records, though references to related CKOs are supported.
    - **Versionable**: metadata carries a semantic version and a lifecycle
      status so updates are traceable.
    - **Multi-modal**: content blocks support text, worked examples, and
      media references; assessment items cover eight question formats.

    Usage in UEIE
    -------------
    Tutoring     → reads ``knowledge_content`` to explain concepts.
    Assessment   → reads ``assessment_items`` to quiz the learner.
    RAG pipeline → chunks and embeds ``knowledge_content.body`` for
                   semantic retrieval.
    """

    model_config = {
        "frozen": False,      # allow updates via metadata.updated_at bumps
        "str_strip_whitespace": True,
        "validate_assignment": True,
    }

    # ── Identity ────────────────────────────────────────────────────────────────
    metadata: CKOMetadata = Field(
        default_factory=CKOMetadata,
        description="Provenance, versioning, and lifecycle metadata.",
    )
    status: CKOStatus = Field(
        default=CKOStatus.DRAFT,
        description="Publication lifecycle state of this CKO.",
    )

    # ── Curriculum placement ────────────────────────────────────────────────────
    curriculum: Curriculum = Field(
        ...,
        description="National curriculum this CKO belongs to.",
    )
    subject: Subject = Field(
        ...,
        description="Subject (and education level) this CKO belongs to.",
    )
    topic: Topic = Field(
        ...,
        description="Specific topic within the subject that this CKO covers.",
    )

    # ── Competencies ────────────────────────────────────────────────────────────
    competencies: list[Competency] = Field(
        default_factory=list,
        description="Competencies this CKO develops.",
        min_length=1,
    )

    # ── Knowledge payload ───────────────────────────────────────────────────────
    knowledge_content: list[KnowledgeContent] = Field(
        ...,
        description="One or more content blocks forming the educational body.",
        min_length=1,
    )

    # ── Assessment ──────────────────────────────────────────────────────────────
    assessment_items: list[AssessmentItem] = Field(
        default_factory=list,
        description="Assessment items that test the learning outcomes.",
    )

    # ── Difficulty summary ──────────────────────────────────────────────────────
    overall_difficulty: DifficultyLevel = Field(
        ...,
        description="Aggregate Bloom's level for the whole CKO.",
    )

    # ── Relations ───────────────────────────────────────────────────────────────
    related_cko_ids: list[str] = Field(
        default_factory=list,
        description="IDs of related CKOs (prerequisites, extensions, siblings).",
    )

    # ── Validators ──────────────────────────────────────────────────────────────

    @field_validator("assessment_items", mode="after")
    @classmethod
    def _unique_assessment_item_codes(
        cls, v: list[AssessmentItem]
    ) -> list[AssessmentItem]:
        codes = [item.code for item in v]
        if len(codes) != len(set(codes)):
            duplicates = {c for c in codes if codes.count(c) > 1}
            raise ValueError(
                f"Duplicate AssessmentItem codes within CKO: {duplicates}"
            )
        return v

    @field_validator("competencies", mode="after")
    @classmethod
    def _unique_competency_codes(
        cls, v: list[Competency]
    ) -> list[Competency]:
        codes = [c.code for c in v]
        if len(codes) != len(set(codes)):
            duplicates = {c for c in codes if codes.count(c) > 1}
            raise ValueError(
                f"Duplicate Competency codes within CKO: {duplicates}"
            )
        return v

    @model_validator(mode="after")
    def _assessment_outcome_codes_reference_topic(
        self,
    ) -> "CanonicalKnowledgeObject":
        """
        Every LearningOutcome code referenced by an AssessmentItem must exist
        in the CKO's topic.
        """
        valid_codes = {lo.code for lo in self.topic.learning_outcomes}
        for item in self.assessment_items:
            unknown = set(item.learning_outcome_codes) - valid_codes
            if unknown:
                raise ValueError(
                    f"AssessmentItem '{item.code}' references unknown "
                    f"LearningOutcome codes: {unknown}.  "
                    f"Valid codes for this topic: {valid_codes}."
                )
        return self

    # ── Convenience helpers ──────────────────────────────────────────────────────

    @property
    def cko_id(self) -> str:
        """Shortcut to the unique CKO identifier."""
        return self.metadata.id

    @property
    def display_title(self) -> str:
        """Human-readable title combining subject, level, and topic."""
        level = self.subject.education_level.grade_or_year
        return f"{self.subject.name} | {level} | {self.topic.name}"

    def to_retrieval_text(self) -> str:
        """
        Concatenate all knowledge body text for embedding / RAG chunking.

        Returns a single string with section separators so the embedding
        pipeline can split it at well-defined boundaries.
        """
        parts: list[str] = [f"# {self.display_title}\n"]
        for block in self.knowledge_content:
            parts.append(f"## {block.title}\n{block.body}")
            for example in block.worked_examples:
                parts.append(f"### Worked Example\n{example}")
        return "\n\n".join(parts)
