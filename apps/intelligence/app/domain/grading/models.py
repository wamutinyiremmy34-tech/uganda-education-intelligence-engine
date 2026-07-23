"""
Grading domain models — genuinely new (no existing model in the codebase
captures a grading scale).

``GradeBand``/``GradingScale`` describe *what a grading scale looks like*
(a named set of score ranges, e.g. Uganda's UNEB Division system, or a
simple pass/fail threshold) — structural definition only. No grading
*logic* lives here: nothing computes a grade from a score, assigns marks,
or aggregates results. Deciding what score maps to what band, and
actually grading a learner's work, is business logic reserved for a
future Marking skill.
"""

from __future__ import annotations

from pydantic import BaseModel, Field, model_validator


class GradeBand(BaseModel):
    """One named score range within a ``GradingScale``."""

    model_config = {"frozen": True, "str_strip_whitespace": True}

    label: str = Field(..., min_length=1, max_length=50, description="e.g. 'Distinction', 'Division 1', 'A'.")
    min_score: float = Field(..., ge=0.0, le=100.0)
    max_score: float = Field(..., ge=0.0, le=100.0)
    description: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def _min_not_above_max(self) -> GradeBand:
        if self.min_score > self.max_score:
            raise ValueError(f"GradeBand '{self.label}': min_score ({self.min_score}) exceeds max_score ({self.max_score}).")
        return self


class GradingScale(BaseModel):
    """
    A named, ordered set of non-overlapping ``GradeBand``s spanning 0-100.

    Structural definition only — see module docstring.
    """

    model_config = {"frozen": True, "str_strip_whitespace": True}

    code: str = Field(..., min_length=1, max_length=32, description="e.g. 'UNEB-DIVISION', 'PASS-FAIL'.")
    name: str = Field(..., min_length=2, max_length=200)
    bands: list[GradeBand] = Field(..., min_length=1)

    @model_validator(mode="after")
    def _bands_do_not_overlap(self) -> GradingScale:
        ordered = sorted(self.bands, key=lambda b: b.min_score)
        for earlier, later in zip(ordered, ordered[1:], strict=False):
            if earlier.max_score > later.min_score:
                raise ValueError(
                    f"GradingScale '{self.code}': bands '{earlier.label}' and '{later.label}' overlap."
                )
        return self

    def band_for_score(self, score: float) -> GradeBand | None:
        """
        Return the band whose range contains *score*, or ``None``.

        A pure range lookup — not "grading logic" in the business sense
        (it makes no pedagogical decision), just a deterministic query
        over the scale's own declared structure.
        """
        for band in self.bands:
            if band.min_score <= score <= band.max_score:
                return band
        return None
