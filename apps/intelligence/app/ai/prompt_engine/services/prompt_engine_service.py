"""
PromptEngineService — the Prompt Engine's facade.

Two capabilities, deliberately split by whether they need real prompt
content:

- ``prepare()`` — always available: resolve the registered template for
  an intent and assemble a ``PromptContext`` for it. No content, no
  rendering.
- ``render()`` — composes a *caller-supplied* ``BasePromptBuilder`` with
  this service's own validator and renderer to produce a final prompt
  string. No concrete ``BasePromptBuilder`` ships in this milestone (see
  ``builders/base.py``), so this method does nothing until a future
  milestone provides one — but the composition itself (build -> validate
  -> render) is real, tested architecture, not a stub.
"""

from __future__ import annotations

from app.ai.models.models import ConversationContext, StudentContext
from app.ai.prompt_engine.builders.base import BasePromptBuilder
from app.ai.prompt_engine.builders.context_builder import BaseContextBuilder, ContextBuilder
from app.ai.prompt_engine.models.models import PromptContext, PromptPreparation, PromptTemplate
from app.ai.prompt_engine.registry.registry import PromptRegistry
from app.ai.prompt_engine.renderers.renderer import BasePromptRenderer, SectionPromptRenderer
from app.ai.prompt_engine.validators.validator import BasePromptValidator, RequiredSectionsValidator
from app.ai.routing.enums import Intent
from app.knowledge.repository.models.models import SearchFilter
from app.retrieval.models.models import RetrievedItem


class PromptValidationError(Exception):
    """Raised by ``render()`` when the built sections fail template validation."""

    def __init__(self, template_id: str, errors: list[str]) -> None:
        self.template_id = template_id
        self.errors = errors
        bullet_list = "\n".join(f"  - {e}" for e in errors)
        super().__init__(f"Prompt for template '{template_id}' failed validation:\n{bullet_list}")


class PromptEngineService:
    def __init__(
        self,
        registry: PromptRegistry | None = None,
        context_builder: BaseContextBuilder | None = None,
        validator: BasePromptValidator | None = None,
        renderer: BasePromptRenderer | None = None,
    ) -> None:
        self._registry = registry or PromptRegistry()
        self._context_builder = context_builder or ContextBuilder()
        self._validator = validator or RequiredSectionsValidator()
        self._renderer = renderer or SectionPromptRenderer()

    def prepare(
        self,
        *,
        intent: Intent,
        student: StudentContext | None = None,
        conversation: ConversationContext | None = None,
        curriculum_filter: SearchFilter | None = None,
        retrieved_ckos: list[RetrievedItem] | None = None,
        conversation_history: list[str] | None = None,
        extra: dict[str, object] | None = None,
    ) -> PromptPreparation:
        """Resolve *intent*'s registered template and assemble a matching ``PromptContext``."""
        template = self._registry.get(intent)
        context = self._context_builder.build(
            intent=intent,
            student=student,
            conversation=conversation,
            curriculum_filter=curriculum_filter,
            retrieved_ckos=retrieved_ckos,
            conversation_history=conversation_history,
            extra=extra,
        )
        return PromptPreparation(template=template, context=context)

    def render(
        self,
        template: PromptTemplate,
        context: PromptContext,
        builder: BasePromptBuilder,
    ) -> str:
        """
        Build, validate, and render one final prompt string.

        Raises:
            PromptValidationError: If *builder*'s output is missing any of
                *template*'s required sections.
        """
        sections = builder.build(template, context)
        errors = self._validator.validate(template, sections)
        if errors:
            raise PromptValidationError(template.template_id, errors)
        return self._renderer.render(sections)
