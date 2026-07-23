"""
Shared evaluation input model.

``EvaluationInput`` is what every metric, scorer, benchmark runner, and
report generator in this package operates on: a generated response plus the
curriculum context it should conform to. Defined once here (rather than
inside ``metrics/`` or ``scorer/``) so every subpackage can depend on it
without depending on each other.

Deliberately decoupled from ``app.engine.orchestrator.Capability`` (a plain
``str`` here, not that enum) so this package has no import-time dependency
on the engine layer — evaluation should be able to run against recorded
responses long after the engine call that produced them.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from app.knowledge.schemas.cko import CanonicalKnowledgeObject


class EvaluationInput(BaseModel):
    """
    What is being evaluated: a generated response, the prompt that produced
    it (if known), and the CKO(s) it should be grounded in / aligned to.
    """

    model_config = {"str_strip_whitespace": True}

    response_text: str = Field(
        ...,
        min_length=1,
        description="The generated text being evaluated (tutor answer, assessment item, etc.).",
    )
    prompt: str | None = Field(
        default=None,
        description="The prompt that produced response_text, if available.",
    )
    capability: str | None = Field(
        default=None,
        description="Free-text capability label (e.g. 'tutor', 'assessment', 'curriculum').",
    )
    source_ckos: list[CanonicalKnowledgeObject] = Field(
        default_factory=list,
        description="The CKO(s) this response should be grounded in / aligned to.",
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Arbitrary pass-through context (request id, learner id, timestamps, ...).",
    )
