"""
GenerationValidator — validates candidate CKO field data before it leaves
the generator.

Two validation layers are applied, in order, without ever raising:

  1. **Pydantic model construction** — the structural constraints already
     declared on the schema (required fields, string lengths, patterns, and
     each model's own ``field_validator`` / ``model_validator`` rules).
  2. **``CKOValidator`` registry rules** — the cross-object business rules
     in ``app.knowledge.validators`` that run once a full
     ``CanonicalKnowledgeObject`` exists.

Both layers are exercised so that a rejected CKO can be reported with every
violation found, not just the first one encountered.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from pydantic import ValidationError

from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.validators.registry import CKOValidator


@dataclass(frozen=True)
class ValidationOutcome:
    """Result of attempting to build and validate one CKO."""

    cko: CanonicalKnowledgeObject | None
    errors: list[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return self.cko is not None and not self.errors


class GenerationValidator:
    """
    Builds a ``CanonicalKnowledgeObject`` from keyword arguments and validates
    it, collecting every violation instead of raising on the first one.
    """

    def build_and_validate(self, **kwargs: Any) -> ValidationOutcome:
        """
        Attempt to construct a ``CanonicalKnowledgeObject`` from *kwargs* and
        run the full ``CKOValidator`` rule set against it.

        Returns a ``ValidationOutcome`` whose ``cko`` is ``None`` whenever any
        Pydantic construction error or registry rule violation occurred;
        ``errors`` always contains the complete list of problems found.
        """
        try:
            cko = CanonicalKnowledgeObject(**kwargs)
        except ValidationError as exc:
            return ValidationOutcome(cko=None, errors=_format_pydantic_errors(exc))

        registry_errors = CKOValidator.validate(cko)
        if registry_errors:
            return ValidationOutcome(cko=None, errors=registry_errors)

        return ValidationOutcome(cko=cko, errors=[])


def _format_pydantic_errors(exc: ValidationError) -> list[str]:
    """Render Pydantic's structured error list as human-readable strings."""
    formatted: list[str] = []
    for error in exc.errors():
        location = ".".join(str(part) for part in error["loc"]) or "<root>"
        formatted.append(f"{location}: {error['msg']}")
    return formatted
