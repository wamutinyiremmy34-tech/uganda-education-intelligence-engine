"""CurriculumAlignmentChecker — reports how completely one subject's topics are aligned to competencies."""

from __future__ import annotations

from app.intelligence.competencies.mapper import BaseCompetencyMapper, CompetencyMapper
from app.intelligence.competencies.models import AlignmentGap, CurriculumAlignmentReport
from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.schemas.enums import SubjectArea

_NO_COMPETENCIES_REASON = "No competencies attached to this topic's CKO(s)."


class CurriculumAlignmentChecker:
    """Checks, for one subject, which topics have at least one competency attached."""

    def __init__(self, knowledge_repository: KnowledgeRepository, competency_mapper: BaseCompetencyMapper | None = None) -> None:
        self._repository = knowledge_repository
        self._mapper = competency_mapper or CompetencyMapper(knowledge_repository)

    def check_subject(self, subject_area: SubjectArea) -> CurriculumAlignmentReport:
        ckos_by_topic: dict[str, CanonicalKnowledgeObject] = {}
        for cko in self._repository.find_by_subject(subject_area):
            ckos_by_topic[cko.topic.code] = cko

        gaps: list[AlignmentGap] = []
        topics_with_competencies = 0
        competency_codes: set[str] = set()

        for topic_code, cko in ckos_by_topic.items():
            if not cko.competencies:
                gaps.append(AlignmentGap(subject_area=subject_area, topic_code=topic_code, reason=_NO_COMPETENCIES_REASON))
                continue
            topics_with_competencies += 1
            competency_codes.update(c.code for c in cko.competencies)

        return CurriculumAlignmentReport(
            subject_area=subject_area,
            total_topics=len(ckos_by_topic),
            topics_with_competencies=topics_with_competencies,
            total_competencies_referenced=len(competency_codes),
            gaps=gaps,
        )
