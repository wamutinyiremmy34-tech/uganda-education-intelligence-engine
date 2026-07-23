"""
Tests for app.ai.context — BaseContextBuilder contract and ContextBuilder's
deterministic assembly, including the curriculum SearchFilter derivation.
"""

from __future__ import annotations

import pytest

from app.ai.context.builder import BaseContextBuilder, ContextBuilder
from app.ai.models.models import AIRequest, StudentContext
from app.knowledge.schemas.enums import EducationLevel, SubjectArea
from app.retrieval.models.models import RetrievedItem


class TestBaseContextBuilder:
    def test_cannot_instantiate_directly(self) -> None:
        with pytest.raises(TypeError):
            BaseContextBuilder()  # type: ignore[abstract]


class TestContextBuilder:
    def test_carries_student_and_conversation_through_unchanged(self) -> None:
        request = AIRequest(text="hi", student=StudentContext(student_id="s-1"))
        builder = ContextBuilder()

        context = builder.build(request)

        assert context.student.student_id == "s-1"
        assert context.request is request

    def test_no_curriculum_fields_yields_no_filter(self) -> None:
        request = AIRequest(text="hi")
        builder = ContextBuilder()

        context = builder.build(request)

        assert context.curriculum_filter is None

    def test_subject_area_produces_a_filter(self) -> None:
        request = AIRequest(text="hi", subject_area=SubjectArea.MATHEMATICS)
        builder = ContextBuilder()

        context = builder.build(request)

        assert context.curriculum_filter is not None
        assert context.curriculum_filter.subject_area == SubjectArea.MATHEMATICS

    def test_filter_combines_request_and_student_fields(self) -> None:
        request = AIRequest(
            text="hi",
            subject_area=SubjectArea.MATHEMATICS,
            topic_code="T-003",
            curriculum_version_id="UG-PRI-2018-r2",
            student=StudentContext(grade_or_year="P5", education_level=EducationLevel.PRIMARY),
        )
        builder = ContextBuilder()

        context = builder.build(request)
        assert context.curriculum_filter is not None

        filters = context.curriculum_filter
        assert filters.subject_area == SubjectArea.MATHEMATICS
        assert filters.topic_code == "T-003"
        assert filters.curriculum_version_id == "UG-PRI-2018-r2"
        assert filters.grade_or_year == "P5"
        assert filters.education_level == EducationLevel.PRIMARY

    def test_student_grade_alone_still_produces_a_filter(self) -> None:
        request = AIRequest(text="hi", student=StudentContext(grade_or_year="P5"))
        builder = ContextBuilder()

        context = builder.build(request)

        assert context.curriculum_filter is not None
        assert context.curriculum_filter.grade_or_year == "P5"

    def test_retrieved_ckos_defaults_to_empty_when_not_supplied(self) -> None:
        request = AIRequest(text="hi")
        builder = ContextBuilder()

        context = builder.build(request)

        assert context.retrieved_ckos == []

    def test_retrieved_ckos_passed_through_when_supplied(
        self, sample_cko_for_ai_tests: object
    ) -> None:
        request = AIRequest(text="hi")
        builder = ContextBuilder()
        item = RetrievedItem(cko=sample_cko_for_ai_tests, score=0.9, rank=1)  # type: ignore[arg-type]

        context = builder.build(request, retrieved_ckos=[item])

        assert len(context.retrieved_ckos) == 1
        assert context.retrieved_ckos[0].score == 0.9
