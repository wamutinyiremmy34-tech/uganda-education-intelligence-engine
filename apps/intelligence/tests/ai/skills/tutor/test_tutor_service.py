"""
Tests for TutorService — the full flow, using a real AIOrchestrator (cheap,
deterministic, no I/O — never mocked, so "do not bypass the AI
Orchestrator" is actually exercised) plus FakeRetrievalProvider and FakeLLM
(the two collaborators with real I/O / heavy external state, mocked per
the task's own instruction).
"""

from __future__ import annotations

import json

import pytest

from app.ai.orchestrator.orchestrator import AIOrchestrator
from app.ai.skills.tutor.models.models import TutorRequest
from app.ai.skills.tutor.services.exceptions import (
    TutorLLMError,
    TutorRequestValidationError,
    TutorRetrievalError,
)
from app.ai.skills.tutor.services.tutor_service import TutorService
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.schemas.enums import SubjectArea
from app.retrieval.models.models import RetrievedItem
from tests.ai.skills.tutor.conftest import FakeLLM, FakeRetrievalProvider

_STRUCTURED_LLM_TEXT = json.dumps(
    {
        "answer": "A fraction represents a part of a whole.",
        "key_points": ["numerator", "denominator"],
        "examples": ["1/2 is one half"],
        "practice_questions": ["What is 1/4 + 1/4?"],
        "learning_outcomes": ["Understand fractions"],
    }
)


def _service(retrieval: FakeRetrievalProvider, llm: FakeLLM) -> TutorService:
    return TutorService(AIOrchestrator(), retrieval, llm)


class TestPromptCreation:
    async def test_prompt_sent_to_llm_includes_the_student_question(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        service = _service(fake_retrieval_provider, fake_llm)

        await service.tutor(TutorRequest(text="What is a fraction?"))

        assert len(fake_llm.received_requests) == 1
        assert "What is a fraction?" in fake_llm.received_requests[0].prompt

    async def test_prompt_includes_retrieved_knowledge(
        self,
        fake_retrieval_provider: FakeRetrievalProvider,
        fake_llm: FakeLLM,
        sample_cko_for_ai_tests: CanonicalKnowledgeObject,
    ) -> None:
        fake_retrieval_provider._items = [RetrievedItem(cko=sample_cko_for_ai_tests, score=0.9, rank=1)]
        service = _service(fake_retrieval_provider, fake_llm)

        await service.tutor(TutorRequest(text="Tell me about this topic"))

        prompt = fake_llm.received_requests[0].prompt
        assert sample_cko_for_ai_tests.to_retrieval_text() in prompt


class TestResponseCreation:
    async def test_structured_llm_response_populates_every_field(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        fake_llm._response_text = _STRUCTURED_LLM_TEXT
        service = _service(fake_retrieval_provider, fake_llm)

        response = await service.tutor(TutorRequest(text="What is a fraction?"))

        assert response.answer == "A fraction represents a part of a whole."
        assert response.key_points == ["numerator", "denominator"]
        assert response.examples == ["1/2 is one half"]
        assert response.practice_questions == ["What is 1/4 + 1/4?"]
        assert response.learning_outcomes == ["Understand fractions"]
        assert 0.0 <= response.confidence <= 1.0

    async def test_metadata_proves_the_orchestrator_and_llm_were_used(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        service = _service(fake_retrieval_provider, fake_llm)

        response = await service.tutor(TutorRequest(text="What is a fraction?"))

        assert response.metadata["intent"] == "tutor"
        assert response.metadata["skill_name"] == "tutor_skill"
        assert response.metadata["prompt_template_id"] == "tutor.v1"
        assert response.metadata["llm_provider"] == "fake"

    async def test_unstructured_llm_response_falls_back_gracefully(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        fake_llm._response_text = "just plain prose, not json"
        service = _service(fake_retrieval_provider, fake_llm)

        response = await service.tutor(TutorRequest(text="What is a fraction?"))

        assert response.answer == "just plain prose, not json"
        assert response.key_points == []
        assert response.metadata["response_is_structured"] is False


class TestOrchestratorAndRetrievalAreNeverBypassed:
    async def test_retrieval_is_called_when_the_plan_requires_it(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        service = _service(fake_retrieval_provider, fake_llm)

        await service.tutor(TutorRequest(text="What is a fraction?"))

        assert len(fake_retrieval_provider.received_queries) == 1
        assert fake_retrieval_provider.received_queries[0].text == "What is a fraction?"

    async def test_retrieval_query_uses_the_orchestrator_curriculum_filter(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        service = _service(fake_retrieval_provider, fake_llm)

        await service.tutor(TutorRequest(text="hi", subject_area=SubjectArea.MATHEMATICS))

        query = fake_retrieval_provider.received_queries[0]
        assert query.filters is not None
        assert query.filters.subject_area == SubjectArea.MATHEMATICS

    async def test_source_cko_ids_in_metadata_come_from_real_retrieval_results(
        self,
        fake_retrieval_provider: FakeRetrievalProvider,
        fake_llm: FakeLLM,
        sample_cko_for_ai_tests: CanonicalKnowledgeObject,
    ) -> None:
        fake_retrieval_provider._items = [RetrievedItem(cko=sample_cko_for_ai_tests, score=0.9, rank=1)]
        service = _service(fake_retrieval_provider, fake_llm)

        response = await service.tutor(TutorRequest(text="hi"))

        assert response.metadata["source_cko_ids"] == [sample_cko_for_ai_tests.cko_id]


class TestErrorHandling:
    async def test_topic_code_without_subject_area_raises_validation_error(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        service = _service(fake_retrieval_provider, fake_llm)

        with pytest.raises(TutorRequestValidationError):
            await service.tutor(TutorRequest(text="hi", topic_code="T1"))

        assert fake_retrieval_provider.received_queries == []
        assert fake_llm.received_requests == []

    async def test_retrieval_failure_is_wrapped(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        fake_retrieval_provider.raise_error = RuntimeError("vector store unavailable")
        service = _service(fake_retrieval_provider, fake_llm)

        with pytest.raises(TutorRetrievalError):
            await service.tutor(TutorRequest(text="hi"))

        assert fake_llm.received_requests == []

    async def test_llm_failure_is_wrapped(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        fake_llm.raise_error = RuntimeError("provider unreachable")
        service = _service(fake_retrieval_provider, fake_llm)

        with pytest.raises(TutorLLMError):
            await service.tutor(TutorRequest(text="hi"))


class TestEvaluationIntegration:
    async def test_grounded_answer_yields_higher_confidence_than_ungrounded(
        self,
        fake_retrieval_provider: FakeRetrievalProvider,
        sample_cko_for_ai_tests: CanonicalKnowledgeObject,
    ) -> None:
        fake_retrieval_provider._items = [RetrievedItem(cko=sample_cko_for_ai_tests, score=0.9, rank=1)]
        key_term = sample_cko_for_ai_tests.knowledge_content[0].key_terms[0]

        grounded_llm = FakeLLM(
            response_text=json.dumps({"answer": f"This uses {key_term} " * 10})
        )
        ungrounded_llm = FakeLLM(response_text=json.dumps({"answer": "Totally unrelated text."}))

        grounded_response = await _service(fake_retrieval_provider, grounded_llm).tutor(
            TutorRequest(text="hi")
        )
        ungrounded_response = await _service(fake_retrieval_provider, ungrounded_llm).tutor(
            TutorRequest(text="hi")
        )

        assert grounded_response.confidence > ungrounded_response.confidence

    async def test_rubric_metadata_is_present(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        service = _service(fake_retrieval_provider, fake_llm)

        response = await service.tutor(TutorRequest(text="hi"))

        assert response.metadata["rubric_code"] == "tutor-response-v1"
        assert isinstance(response.metadata["rubric_score"], float)
