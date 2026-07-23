"""
CompetencyLookupService — read-optimised facade over a
``BaseCompetencyMapper`` for the "just give me this one thing" queries a
caller (a future skill, an API route, a report) most often needs, without
each caller re-deriving a full ``CompetencyMapping`` by hand.
"""

from __future__ import annotations

from app.domain.competency import Competency
from app.intelligence.competencies.mapper import BaseCompetencyMapper
from app.intelligence.competencies.models import CompetencyMapping


class CompetencyLookupService:
    def __init__(self, mapper: BaseCompetencyMapper) -> None:
        self._mapper = mapper

    def get_competency(self, competency_code: str) -> Competency | None:
        """The ``Competency`` definition for *competency_code*, or ``None`` if never seen."""
        return self._mapper.build_mapping(competency_code).competency

    def get_mapping(self, competency_code: str) -> CompetencyMapping:
        return self._mapper.build_mapping(competency_code)

    def list_all_competency_codes(self) -> list[str]:
        return self._mapper.all_competency_codes()
