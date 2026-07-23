"""
KnowledgeContent and AssessmentItem models.

These models carry the actual educational payload of a CKO:
  - ``KnowledgeContent``  — the explanatory body (text, worked examples, hints)
  - ``AssessmentItem``    — a single testable question with answer and rationale
"""

from pydantic import BaseModel, Field, field_validator, model_validator

from app.knowledge.schemas.enums import (
    AssessmentItemType,
    ContentType,
    DifficultyLevel,
)

# ── Assessment Item ─────────────────────────────────────────────────────────────


class AssessmentItem(BaseModel):
    """
    A single assessment question tied to one or more learning outcomes.

    The model supports every item type declared in ``AssessmentItemType``.
    Validation rules depend on the ``item_type``:
      - MULTIPLE_CHOICE: ``options`` must have ≥ 2 entries.
      - TRUE_FALSE: ``options`` must be exactly ["True", "False"].
      - All types: ``correct_answer`` must be non-empty.
    """

    model_config = {"frozen": True, "str_strip_whitespace": True}

    code: str = Field(
        ...,
        min_length=1,
        max_length=32,
        description="Unique item code within the CKO, e.g. 'Q-001'.",
    )
    question: str = Field(
        ...,
        min_length=5,
        max_length=2000,
        description="The question text presented to the learner.",
    )
    item_type: AssessmentItemType = Field(
        ...,
        description="Format of the assessment item.",
    )
    difficulty: DifficultyLevel = Field(
        ...,
        description="Bloom's level this item tests.",
    )
    options: list[str] = Field(
        default_factory=list,
        description=(
            "Answer options for MCQ / True-False / Matching items. "
            "Empty for open-ended types."
        ),
    )
    correct_answer: str = Field(
        ...,
        min_length=1,
        description=(
            "The definitive correct answer.  For MCQ this is the option text; "
            "for calculation items this is the numeric/expression answer."
        ),
    )
    explanation: str = Field(
        ...,
        min_length=5,
        max_length=2000,
        description="Full rationale explaining why the correct answer is correct.",
    )
    marks: int = Field(
        default=1,
        ge=1,
        le=100,
        description="Marks awarded for a fully correct response.",
    )
    learning_outcome_codes: list[str] = Field(
        default_factory=list,
        description="LearningOutcome codes this item directly assesses.",
    )
    hints: list[str] = Field(
        default_factory=list,
        description="Optional progressive hints surfaced to struggling learners.",
    )

    @model_validator(mode="after")
    def _validate_options_for_type(self) -> "AssessmentItem":
        match self.item_type:
            case AssessmentItemType.MULTIPLE_CHOICE:
                if len(self.options) < 2:
                    raise ValueError(
                        "MULTIPLE_CHOICE items require at least 2 options; "
                        f"got {len(self.options)}."
                    )
                if self.correct_answer not in self.options:
                    raise ValueError(
                        f"correct_answer '{self.correct_answer}' must appear "
                        "in the options list for a MULTIPLE_CHOICE item."
                    )
            case AssessmentItemType.TRUE_FALSE:
                normalised = [o.strip().lower() for o in self.options]
                if sorted(normalised) != ["false", "true"]:
                    raise ValueError(
                        "TRUE_FALSE items must have options=['True', 'False']; "
                        f"got {self.options}."
                    )
                if self.correct_answer.strip().lower() not in ("true", "false"):
                    raise ValueError(
                        "TRUE_FALSE correct_answer must be 'True' or 'False'."
                    )
        return self


# ── Knowledge Content ───────────────────────────────────────────────────────────


class KnowledgeContent(BaseModel):
    """
    The primary educational payload of a CKO.

    A KnowledgeContent block carries the explanatory body that the tutor
    layer uses to teach, the RAG pipeline uses to chunk and embed, and
    the assessment layer uses as the context for question generation.

    Multiple KnowledgeContent blocks may exist within a single CKO to
    represent different aspects or representations of the same concept
    (e.g. a textual explanation plus a worked example).
    """

    model_config = {"frozen": True, "str_strip_whitespace": True}

    content_type: ContentType = Field(
        ...,
        description="Nature of this content block.",
    )
    title: str = Field(
        ...,
        min_length=2,
        max_length=300,
        description="Short descriptive title for this content block.",
    )
    body: str = Field(
        ...,
        min_length=10,
        description="The full explanatory text in Markdown.",
    )
    worked_examples: list[str] = Field(
        default_factory=list,
        description=(
            "Step-by-step worked examples in Markdown. "
            "Required when content_type is WORKED_EXAMPLE."
        ),
    )
    key_terms: list[str] = Field(
        default_factory=list,
        description="Domain vocabulary terms introduced or relied upon here.",
    )
    prerequisite_knowledge: list[str] = Field(
        default_factory=list,
        description="Brief descriptions of knowledge a learner needs beforehand.",
    )
    media_references: list[str] = Field(
        default_factory=list,
        description=(
            "URIs or identifiers for images, diagrams, or video that "
            "supplement this content block."
        ),
    )

    @field_validator("worked_examples", mode="after")
    @classmethod
    def _examples_non_empty_strings(cls, v: list[str]) -> list[str]:
        for ex in v:
            if not ex.strip():
                raise ValueError("Each worked example must be a non-empty string.")
        return v

    @model_validator(mode="after")
    def _require_examples_for_worked_example_type(self) -> "KnowledgeContent":
        if (
            self.content_type == ContentType.WORKED_EXAMPLE
            and not self.worked_examples
        ):
            raise ValueError(
                "content_type WORKED_EXAMPLE requires at least one entry "
                "in worked_examples."
            )
        return self
