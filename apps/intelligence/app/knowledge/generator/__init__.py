"""
knowledge.generator — deterministic IntermediateDocument → CKO conversion.

No LLM calls, no embeddings, no vector store access — every CKO field is
derived from an ``IntermediateDocument`` via rule-based mapping and validated
against the existing Pydantic schema plus ``CKOValidator``.

Usage::

    from app.knowledge.generator import CKOGenerator

    result = CKOGenerator().generate(intermediate_document)
    if result.is_successful:
        for cko in result.ckos:
            ...
    else:
        print(result.document_errors)
"""

from app.knowledge.generator.generator import (
    GENERATOR_VERSION,
    CKOGenerationOutcome,
    CKOGenerator,
    DocumentGenerationResult,
)
from app.knowledge.generator.mapper import CKOFieldMapper, TopicBlock
from app.knowledge.generator.validator import GenerationValidator, ValidationOutcome

__all__ = [
    "CKOGenerator",
    "CKOGenerationOutcome",
    "DocumentGenerationResult",
    "GENERATOR_VERSION",
    "CKOFieldMapper",
    "TopicBlock",
    "GenerationValidator",
    "ValidationOutcome",
]
