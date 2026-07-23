"""
knowledge.validators — public re-exports.

Usage::

    from app.knowledge.validators import CKOValidator
    from app.knowledge.validators import rules
"""

from app.knowledge.validators.registry import CKOValidator

__all__ = ["CKOValidator"]
