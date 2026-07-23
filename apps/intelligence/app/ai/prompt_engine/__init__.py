"""
The Prompt Engine — skill-agnostic prompt architecture (builders,
templates, registry, renderers, validators). See ``README.md`` for the
full design and its relationship to ``app.ai.prompts`` and
``app.ai.skills.tutor.prompts``.

No prompt content is authored anywhere in this package.
"""

from __future__ import annotations

from app.ai.prompt_engine.builders.base import BasePromptBuilder
from app.ai.prompt_engine.builders.context_builder import BaseContextBuilder, ContextBuilder
from app.ai.prompt_engine.models.models import (
    PromptContext,
    PromptPreparation,
    PromptSection,
    PromptTemplate,
)
from app.ai.prompt_engine.registry.registry import PromptRegistry
from app.ai.prompt_engine.renderers.renderer import BasePromptRenderer, SectionPromptRenderer
from app.ai.prompt_engine.services.prompt_engine_service import (
    PromptEngineService,
    PromptValidationError,
)
from app.ai.prompt_engine.validators.token_counter import count_tokens
from app.ai.prompt_engine.validators.validator import BasePromptValidator, RequiredSectionsValidator

__all__ = [
    "BaseContextBuilder",
    "BasePromptBuilder",
    "BasePromptRenderer",
    "BasePromptValidator",
    "ContextBuilder",
    "PromptContext",
    "PromptEngineService",
    "PromptPreparation",
    "PromptRegistry",
    "PromptSection",
    "PromptTemplate",
    "PromptValidationError",
    "RequiredSectionsValidator",
    "SectionPromptRenderer",
    "count_tokens",
]
