"""Tests for TutorPromptBuilder — prompt creation from a TutorContext."""

from __future__ import annotations

from app.ai.skills.tutor.models.models import TutorContext, TutorRequest
from app.ai.skills.tutor.prompts.builder import TutorPromptBuilder
from app.ai.skills.tutor.prompts.templates import (
    CONVERSATION_HISTORY_HEADER,
    NO_RETRIEVED_KNOWLEDGE_NOTE,
    STUDENT_QUESTION_HEADER,
    TUTOR_SYSTEM_PROMPT,
)
from app.knowledge.repository.models.models import SearchFilter
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.schemas.enums import SubjectArea
from app.retrieval.models.models import RetrievedItem


class TestTutorPromptBuilder:
    def test_includes_the_system_prompt(self) -> None:
        context = TutorContext(request=TutorRequest(text="What is a fraction?"))

        prompt = TutorPromptBuilder().build(context)

        assert TUTOR_SYSTEM_PROMPT in prompt

    def test_includes_the_student_question(self) -> None:
        context = TutorContext(request=TutorRequest(text="What is a fraction?"))

        prompt = TutorPromptBuilder().build(context)

        assert STUDENT_QUESTION_HEADER in prompt
        assert "What is a fraction?" in prompt

    def test_omits_curriculum_context_section_when_filter_is_empty(self) -> None:
        context = TutorContext(request=TutorRequest(text="hi"), curriculum_filter=SearchFilter())

        prompt = TutorPromptBuilder().build(context)

        assert "## Curriculum Context" not in prompt

    def test_includes_curriculum_context_when_filter_is_set(self) -> None:
        context = TutorContext(
            request=TutorRequest(text="hi"),
            curriculum_filter=SearchFilter(subject_area=SubjectArea.MATHEMATICS, topic_code="T1"),
        )

        prompt = TutorPromptBuilder().build(context)

        assert "## Curriculum Context" in prompt
        assert "mathematics" in prompt
        assert "T1" in prompt

    def test_notes_when_no_knowledge_was_retrieved(self) -> None:
        context = TutorContext(request=TutorRequest(text="hi"))

        prompt = TutorPromptBuilder().build(context)

        assert NO_RETRIEVED_KNOWLEDGE_NOTE in prompt

    def test_includes_retrieved_cko_text(self, sample_cko_for_ai_tests: CanonicalKnowledgeObject) -> None:
        item = RetrievedItem(cko=sample_cko_for_ai_tests, score=0.9, rank=1)
        context = TutorContext(request=TutorRequest(text="hi"), retrieved_ckos=[item])

        prompt = TutorPromptBuilder().build(context)

        assert "## Retrieved Knowledge" in prompt
        assert sample_cko_for_ai_tests.to_retrieval_text() in prompt
        assert NO_RETRIEVED_KNOWLEDGE_NOTE not in prompt

    def test_sections_appear_in_the_documented_order(
        self, sample_cko_for_ai_tests: CanonicalKnowledgeObject
    ) -> None:
        item = RetrievedItem(cko=sample_cko_for_ai_tests, score=0.9, rank=1)
        context = TutorContext(
            request=TutorRequest(text="my question"),
            curriculum_filter=SearchFilter(subject_area=SubjectArea.MATHEMATICS),
            retrieved_ckos=[item],
            conversation_history=["Student: earlier question", "Tutor: earlier answer"],
        )

        prompt = TutorPromptBuilder().build(context)

        system_pos = prompt.index(TUTOR_SYSTEM_PROMPT)
        curriculum_pos = prompt.index("## Curriculum Context")
        knowledge_pos = prompt.index("## Retrieved Knowledge")
        history_pos = prompt.index(CONVERSATION_HISTORY_HEADER)
        question_pos = prompt.index(STUDENT_QUESTION_HEADER)
        assert system_pos < curriculum_pos < knowledge_pos < history_pos < question_pos

    def test_omits_conversation_history_section_when_empty(self) -> None:
        context = TutorContext(request=TutorRequest(text="hi"))

        prompt = TutorPromptBuilder().build(context)

        assert CONVERSATION_HISTORY_HEADER not in prompt

    def test_includes_conversation_history_when_present(self) -> None:
        context = TutorContext(
            request=TutorRequest(text="hi"),
            conversation_history=["Student: what is a numerator?", "Tutor: the top number."],
        )

        prompt = TutorPromptBuilder().build(context)

        assert CONVERSATION_HISTORY_HEADER in prompt
        assert "Student: what is a numerator?" in prompt
        assert "Tutor: the top number." in prompt
