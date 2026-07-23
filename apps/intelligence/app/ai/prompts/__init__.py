"""
ai.prompts — public re-exports.

Usage::

    from app.ai.prompts import PromptTemplate, BasePromptSelector, DeterministicPromptSelector
"""

from app.ai.prompts.template import (
    BasePromptSelector,
    DeterministicPromptSelector,
    PromptTemplate,
)

__all__ = ["PromptTemplate", "BasePromptSelector", "DeterministicPromptSelector"]
