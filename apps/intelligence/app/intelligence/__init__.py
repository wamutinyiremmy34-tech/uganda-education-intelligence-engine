"""
The Educational Intelligence Layer (EIL): Competency Engine, Learning
Path Engine, Recommendation Engine, Student Model, and Knowledge
Analytics. See ``README.md`` for the full architecture and its
relationship to ``app.knowledge``, ``app.quality``, and ``app.learning``.

No LLM calls, no tutoring logic, and the Retrieval Layer is untouched.
"""

from __future__ import annotations

from app.intelligence.services.intelligence_service import IntelligenceService

__all__ = ["IntelligenceService"]
