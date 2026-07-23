"""
SubjectArea — re-exported, not redefined.

``app.knowledge.schemas.enums.SubjectArea`` is already the canonical,
validated vocabulary of Ugandan curriculum subject areas, used throughout
``app.knowledge`` and every layer built on top of it (Retrieval, AI
Orchestrator, Tutor Skill). Defining a second, parallel ``SubjectArea``
here would create exactly the kind of drift risk Clean Architecture's
single-source-of-truth principle exists to prevent. This module re-exports
the existing enum under the domain layer's namespace so callers can depend
on ``app.domain.subjects`` without needing to know the concept currently
lives physically in ``app.knowledge`` — see the package README's
"Relationship to app.knowledge.schemas" section for the full rationale.
"""

from __future__ import annotations

from app.knowledge.schemas.enums import SubjectArea

__all__ = ["SubjectArea"]
