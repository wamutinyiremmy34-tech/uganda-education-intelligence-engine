"""
PromptRegistry — mutable Intent -> PromptTemplate lookup.

Unlike ``app.ai.prompts.template.DeterministicPromptSelector`` (a
read-only selector over a fixed dict, used inside ``AIOrchestrator.plan()``
to name a template id), ``PromptRegistry`` also supports ``register()`` —
skills can add or override templates at runtime, which is what a future
milestone authoring real prompt content for, say, the Marking skill would
call. No content is registered by anything in this milestone; only the
six placeholder defaults (see ``templates/defaults.py``) are pre-loaded.
"""

from __future__ import annotations

from app.ai.prompt_engine.models.models import PromptTemplate
from app.ai.prompt_engine.templates.defaults import DEFAULT_TEMPLATES
from app.ai.routing.enums import Intent


class PromptRegistry:
    """Stateful Intent -> PromptTemplate registry, seeded with placeholder defaults."""

    def __init__(self, templates: dict[Intent, PromptTemplate] | None = None) -> None:
        self._templates: dict[Intent, PromptTemplate] = (
            dict(templates) if templates is not None else dict(DEFAULT_TEMPLATES)
        )

    def register(self, template: PromptTemplate) -> None:
        """Register (or overwrite) the template for ``template.intent``."""
        self._templates[template.intent] = template

    def get(self, intent: Intent) -> PromptTemplate | None:
        """Return the registered ``PromptTemplate`` for *intent*, or ``None``."""
        return self._templates.get(intent)

    def unregister(self, intent: Intent) -> bool:
        """Remove the template registered for *intent*, if any. Returns True if one was removed."""
        return self._templates.pop(intent, None) is not None

    def all_templates(self) -> list[PromptTemplate]:
        """Every currently-registered template."""
        return list(self._templates.values())
