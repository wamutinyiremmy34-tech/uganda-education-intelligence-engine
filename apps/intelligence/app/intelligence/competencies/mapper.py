"""
BaseCompetencyMapper — abstract contract for mapping competencies to the
curriculum content that develops them.

``CompetencyMapper`` builds its index by reading a ``KnowledgeRepository``
directly — every ``CanonicalKnowledgeObject`` already carries its own
``competencies`` list (see ``app.knowledge.schemas.cko``), so no new
storage or duplicate bookkeeping is needed; this class is purely a
read-side query layer over data the Knowledge Repository already owns.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.domain.competency import Competency
from app.intelligence.competencies.models import CompetencyMapping
from app.intelligence.models.models import TopicReference
from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.knowledge.schemas.enums import SubjectArea


class BaseCompetencyMapper(ABC):
    """Abstract contract: map competencies to the topics/CKOs that develop them, and back."""

    @abstractmethod
    def competencies_for_topic(self, subject_area: SubjectArea, topic_code: str) -> list[Competency]:
        """Every distinct ``Competency`` attached to CKOs for this topic."""
        ...

    @abstractmethod
    def topics_for_competency(self, competency_code: str) -> list[TopicReference]:
        """Every distinct topic whose CKOs reference this competency code."""
        ...

    @abstractmethod
    def ckos_for_competency(self, competency_code: str) -> list[str]:
        """Every CKO id that references this competency code."""
        ...

    @abstractmethod
    def all_competency_codes(self) -> list[str]:
        """Every distinct competency code seen anywhere in the repository."""
        ...

    @abstractmethod
    def build_mapping(self, competency_code: str) -> CompetencyMapping:
        """The full ``CompetencyMapping`` for one competency code."""
        ...


class CompetencyMapper(BaseCompetencyMapper):
    """Builds its index on demand from an injected ``KnowledgeRepository``."""

    def __init__(self, knowledge_repository: KnowledgeRepository) -> None:
        self._repository = knowledge_repository

    def competencies_for_topic(self, subject_area: SubjectArea, topic_code: str) -> list[Competency]:
        found: dict[str, Competency] = {}
        for cko in self._repository.find_by_topic(topic_code):
            if cko.subject.subject_area != subject_area:
                continue
            for competency in cko.competencies:
                found[competency.code] = competency
        return list(found.values())

    def topics_for_competency(self, competency_code: str) -> list[TopicReference]:
        seen: set[tuple[SubjectArea, str]] = set()
        references: list[TopicReference] = []
        for cko in self._repository.list():
            if not any(c.code == competency_code for c in cko.competencies):
                continue
            key = (cko.subject.subject_area, cko.topic.code)
            if key not in seen:
                seen.add(key)
                references.append(TopicReference(subject_area=key[0], topic_code=key[1]))
        return references

    def ckos_for_competency(self, competency_code: str) -> list[str]:
        return [
            cko.cko_id for cko in self._repository.list() if any(c.code == competency_code for c in cko.competencies)
        ]

    def all_competency_codes(self) -> list[str]:
        codes: list[str] = []
        for cko in self._repository.list():
            for competency in cko.competencies:
                if competency.code not in codes:
                    codes.append(competency.code)
        return codes

    def build_mapping(self, competency_code: str) -> CompetencyMapping:
        competency: Competency | None = None
        for cko in self._repository.list():
            match = next((c for c in cko.competencies if c.code == competency_code), None)
            if match is not None:
                competency = match
                break

        return CompetencyMapping(
            competency_code=competency_code,
            competency=competency,
            topic_references=self.topics_for_competency(competency_code),
            cko_ids=self.ckos_for_competency(competency_code),
        )
