"""
KnowledgeRepositoryAnalytics and CurriculumCoverageAnalyzer — metrics
computed directly from an injected ``KnowledgeRepository``. No new
storage: every count is a read-side aggregation over CKOs the Knowledge
Repository already owns.
"""

from __future__ import annotations

from app.intelligence.analytics.models import CurriculumCoverageMetrics, RepositoryMetrics
from app.intelligence.competencies.alignment import CurriculumAlignmentChecker
from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.knowledge.schemas.enums import CKOStatus, EducationLevel, SubjectArea


class KnowledgeRepositoryAnalytics:
    """Aggregate counts across every CKO in an injected ``KnowledgeRepository``."""

    def __init__(self, knowledge_repository: KnowledgeRepository) -> None:
        self._repository = knowledge_repository

    def repository_metrics(self) -> RepositoryMetrics:
        ckos = self._repository.list()

        by_subject: dict[SubjectArea, int] = {}
        by_status: dict[CKOStatus, int] = {}
        by_level: dict[EducationLevel, int] = {}
        for cko in ckos:
            by_subject[cko.subject.subject_area] = by_subject.get(cko.subject.subject_area, 0) + 1
            by_status[cko.status] = by_status.get(cko.status, 0) + 1
            level = cko.subject.education_level.level
            by_level[level] = by_level.get(level, 0) + 1

        return RepositoryMetrics(
            total_ckos=len(ckos),
            ckos_by_subject=by_subject,
            ckos_by_status=by_status,
            ckos_by_education_level=by_level,
        )


class CurriculumCoverageAnalyzer:
    """Wraps the Competency Engine's ``CurriculumAlignmentChecker`` as a coverage metric."""

    def __init__(
        self, knowledge_repository: KnowledgeRepository, alignment_checker: CurriculumAlignmentChecker | None = None
    ) -> None:
        self._alignment_checker = alignment_checker or CurriculumAlignmentChecker(knowledge_repository)

    def analyze(self, subject_area: SubjectArea) -> CurriculumCoverageMetrics:
        alignment = self._alignment_checker.check_subject(subject_area)
        return CurriculumCoverageMetrics(subject_area=subject_area, alignment=alignment)
