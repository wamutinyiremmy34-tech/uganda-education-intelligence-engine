"""
Tests for the Competency Engine — mapping, lookup, and curriculum
alignment, against the real bundled CKO sample fixtures.
"""

from __future__ import annotations

from app.intelligence.competencies.alignment import CurriculumAlignmentChecker
from app.intelligence.competencies.lookup import CompetencyLookupService
from app.intelligence.competencies.mapper import CompetencyMapper
from app.knowledge.repository.memory.repository import InMemoryKnowledgeRepository
from app.knowledge.schemas.enums import SubjectArea


class TestCompetencyMapper:
    def test_all_competency_codes_covers_every_sample(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        codes = CompetencyMapper(knowledge_repository).all_competency_codes()

        assert "MTH-P5-C1" in codes
        assert len(codes) == 10  # 5 samples x 2 competencies each

    def test_competencies_for_topic_returns_the_right_competencies(
        self, knowledge_repository: InMemoryKnowledgeRepository
    ) -> None:
        mapper = CompetencyMapper(knowledge_repository)

        competencies = mapper.competencies_for_topic(SubjectArea.MATHEMATICS, "T-003")

        assert {c.code for c in competencies} == {"MTH-P5-C1", "MTH-P5-C2"}

    def test_competencies_for_topic_is_scoped_to_the_given_subject(
        self, knowledge_repository: InMemoryKnowledgeRepository
    ) -> None:
        mapper = CompetencyMapper(knowledge_repository)

        # T-001 exists in multiple subjects in the sample set; scoping to ICT must not
        # return Social Studies' T-001 competencies.
        competencies = mapper.competencies_for_topic(SubjectArea.ICT, "T-001")

        assert {c.code for c in competencies} == {"ICT-S1-C1", "ICT-S1-C2"}

    def test_topics_for_competency_finds_the_right_topic(
        self, knowledge_repository: InMemoryKnowledgeRepository
    ) -> None:
        mapper = CompetencyMapper(knowledge_repository)

        topics = mapper.topics_for_competency("MTH-P5-C1")

        assert len(topics) == 1
        assert topics[0].subject_area == SubjectArea.MATHEMATICS
        assert topics[0].topic_code == "T-003"

    def test_topics_for_competency_of_unknown_code_is_empty(
        self, knowledge_repository: InMemoryKnowledgeRepository
    ) -> None:
        assert CompetencyMapper(knowledge_repository).topics_for_competency("NOPE") == []

    def test_ckos_for_competency_returns_the_carrying_cko(
        self, knowledge_repository: InMemoryKnowledgeRepository
    ) -> None:
        mapper = CompetencyMapper(knowledge_repository)

        cko_ids = mapper.ckos_for_competency("MTH-P5-C1")

        assert len(cko_ids) == 1

    def test_build_mapping_bundles_everything(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        mapping = CompetencyMapper(knowledge_repository).build_mapping("MTH-P5-C1")

        assert mapping.competency is not None
        assert mapping.competency.code == "MTH-P5-C1"
        assert len(mapping.topic_references) == 1
        assert len(mapping.cko_ids) == 1

    def test_build_mapping_of_unknown_competency_has_no_definition(
        self, knowledge_repository: InMemoryKnowledgeRepository
    ) -> None:
        mapping = CompetencyMapper(knowledge_repository).build_mapping("NOPE")

        assert mapping.competency is None
        assert mapping.topic_references == []


class TestCompetencyLookupService:
    def test_get_competency_delegates_to_the_mapper(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        lookup = CompetencyLookupService(CompetencyMapper(knowledge_repository))

        competency = lookup.get_competency("MTH-P5-C1")

        assert competency is not None
        assert competency.code == "MTH-P5-C1"

    def test_get_competency_of_unknown_code_is_none(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        lookup = CompetencyLookupService(CompetencyMapper(knowledge_repository))
        assert lookup.get_competency("NOPE") is None

    def test_list_all_competency_codes(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        lookup = CompetencyLookupService(CompetencyMapper(knowledge_repository))
        assert len(lookup.list_all_competency_codes()) == 10


class TestCurriculumAlignmentChecker:
    def test_fully_aligned_subject_has_no_gaps(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        checker = CurriculumAlignmentChecker(knowledge_repository)

        report = checker.check_subject(SubjectArea.MATHEMATICS)

        assert report.total_topics == 1
        assert report.topics_with_competencies == 1
        assert report.gaps == []
        assert report.coverage_ratio == 1.0

    def test_subject_with_no_ckos_has_zero_coverage(self, knowledge_repository: InMemoryKnowledgeRepository) -> None:
        checker = CurriculumAlignmentChecker(knowledge_repository)

        report = checker.check_subject(SubjectArea.CHEMISTRY)

        assert report.total_topics == 0
        assert report.coverage_ratio == 0.0

    def test_total_competencies_referenced_counts_distinct_codes(
        self, knowledge_repository: InMemoryKnowledgeRepository
    ) -> None:
        report = CurriculumAlignmentChecker(knowledge_repository).check_subject(SubjectArea.MATHEMATICS)
        assert report.total_competencies_referenced == 2
