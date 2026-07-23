"""
Benchmark models — a named, versioned collection of gold-standard test
cases for repeatable evaluation runs (a regression suite for AI quality).
"""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class BenchmarkCase(BaseModel):
    """
    One gold-standard test case: an input prompt, optionally a reference
    ("expected") response, and the curriculum context it relates to.

    ``expected_response`` is optional — many benchmark cases are open-ended
    (e.g. "explain fractions to a P5 learner") and have no single correct
    answer, only a rubric to score against.
    """

    model_config = {"frozen": True, "str_strip_whitespace": True}

    case_id: str = Field(..., min_length=1, max_length=64)
    capability: str | None = Field(default=None)
    prompt: str = Field(..., min_length=1)
    expected_response: str | None = Field(default=None)
    source_cko_ids: list[str] = Field(
        default_factory=list,
        description="CanonicalKnowledgeObject.cko_id values this case's context is drawn from.",
    )
    rubric_code: str | None = Field(
        default=None,
        description="Rubric.code this case should be scored with, if fixed.",
    )
    tags: list[str] = Field(default_factory=list)


class Benchmark(BaseModel):
    """A named, versioned collection of ``BenchmarkCase``s."""

    model_config = {"frozen": True, "str_strip_whitespace": True}

    code: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=2, max_length=200)
    description: str = Field(..., min_length=5, max_length=2000)
    version: str = Field(default="1.0.0", pattern=r"^\d+\.\d+\.\d+$")
    cases: list[BenchmarkCase] = Field(..., min_length=1)

    @field_validator("cases", mode="after")
    @classmethod
    def _unique_case_ids(cls, v: list[BenchmarkCase]) -> list[BenchmarkCase]:
        ids = [c.case_id for c in v]
        if len(ids) != len(set(ids)):
            duplicates = {i for i in ids if ids.count(i) > 1}
            raise ValueError(f"Duplicate BenchmarkCase case_ids within benchmark: {duplicates}")
        return v

    @property
    def case_count(self) -> int:
        return len(self.cases)
