"""
Quality scoring data models.

``QualityScoringInput`` is deliberately decoupled from
``app.pipeline``/``app.knowledge.generator``'s own result types
(``PipelineResult``, ``DocumentGenerationResult``): this package computes
scores from plain, named *signals*, not from those packages' concrete
models. That keeps ``app.quality`` independently testable and reusable —
a caller from any pipeline could populate ``QualityScoringInput`` and get
a score, not just the Knowledge Acquisition Platform. Translating a real
``PipelineResult``/``DocumentGenerationResult`` into these signals is
``app.acquisition``'s job (the consumer adapts to the reusable layer, not
the other way around) — see ``app/acquisition/processing/``.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, model_validator


class ExtractionSignals(BaseModel):
    """Raw signals describing how well document extraction went."""

    model_config = {"frozen": True}

    total_pages: int = Field(default=0, ge=0)
    content_pages: int = Field(default=0, ge=0, description="Pages that yielded actual (non-blank) content.")
    extraction_warnings: int = Field(default=0, ge=0)
    extraction_errors: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def _content_pages_not_above_total(self) -> ExtractionSignals:
        if self.content_pages > self.total_pages:
            raise ValueError(
                f"content_pages ({self.content_pages}) cannot exceed total_pages ({self.total_pages})."
            )
        return self


class ClassificationSignals(BaseModel):
    """Raw signals describing how completely curriculum metadata was detected."""

    model_config = {"frozen": True}

    total_fields: int = Field(default=0, ge=0, description="How many curriculum metadata fields could be detected.")
    detected_fields: int = Field(default=0, ge=0, description="How many of those fields were not UNKNOWN.")
    confidence_notes: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _detected_not_above_total(self) -> ClassificationSignals:
        if self.detected_fields > self.total_fields:
            raise ValueError(
                f"detected_fields ({self.detected_fields}) cannot exceed total_fields ({self.total_fields})."
            )
        return self


class MetadataSignals(BaseModel):
    """Raw signals describing how successful and rich Knowledge Object generation was."""

    model_config = {"frozen": True}

    total_ckos_attempted: int = Field(default=0, ge=0, description="Topic blocks generation was attempted for.")
    ckos_generated: int = Field(default=0, ge=0, description="Topic blocks that produced a valid CKO.")
    ckos_with_learning_outcomes: int = Field(default=0, ge=0)
    ckos_with_assessment_items: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def _generated_not_above_attempted(self) -> MetadataSignals:
        if self.ckos_generated > self.total_ckos_attempted:
            raise ValueError(
                f"ckos_generated ({self.ckos_generated}) cannot exceed total_ckos_attempted ({self.total_ckos_attempted})."
            )
        return self


class QualityScoringInput(BaseModel):
    """Every signal the scorer needs to produce one ``QualityScore``."""

    model_config = {"frozen": True}

    extraction: ExtractionSignals = Field(default_factory=ExtractionSignals)
    classification: ClassificationSignals = Field(default_factory=ClassificationSignals)
    metadata: MetadataSignals = Field(default_factory=MetadataSignals)


class ApprovalThresholds(BaseModel):
    """Configurable minimum scores a job must meet — see the package README."""

    model_config = {"frozen": True}

    minimum_overall_score: float = Field(default=70.0, ge=0.0, le=100.0)
    minimum_extraction_score: float = Field(default=60.0, ge=0.0, le=100.0)
    minimum_classification_score: float = Field(default=60.0, ge=0.0, le=100.0)
    minimum_metadata_score: float = Field(default=60.0, ge=0.0, le=100.0)


class QualityScore(BaseModel):
    """The four scores every generated Knowledge Object must receive."""

    model_config = {"frozen": True}

    extraction_score: float = Field(..., ge=0.0, le=100.0)
    classification_score: float = Field(..., ge=0.0, le=100.0)
    metadata_score: float = Field(..., ge=0.0, le=100.0)
    overall_score: float = Field(..., ge=0.0, le=100.0)
    passed: bool = Field(..., description="Whether every score meets its configured ApprovalThresholds minimum.")
    details: dict[str, Any] = Field(default_factory=dict)
