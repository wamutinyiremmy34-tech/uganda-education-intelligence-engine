"""
Tests for TutorService's Learning Session integration, prompt validation,
and token-count metadata — additive behaviour layered onto the existing,
already-tested tutor() flow (see test_tutor_service.py).
"""

from __future__ import annotations

import pytest

from app.ai.orchestrator.orchestrator import AIOrchestrator
from app.ai.skills.tutor.models.models import TutorRequest
from app.ai.skills.tutor.services.exceptions import TutorPromptValidationError
from app.ai.skills.tutor.services.tutor_service import TutorService
from app.learning.models.models import ConversationRole, ConversationTurn, LearningSession
from tests.ai.skills.tutor.conftest import FakeLLM, FakeRetrievalProvider


def _service(retrieval: FakeRetrievalProvider, llm: FakeLLM) -> TutorService:
    return TutorService(AIOrchestrator(), retrieval, llm)


class TestConversationHistoryIntegration:
    async def test_no_session_means_no_conversation_history_in_the_prompt(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        service = _service(fake_retrieval_provider, fake_llm)

        await service.tutor(TutorRequest(text="What is a fraction?"))

        assert "Conversation History" not in fake_llm.received_requests[0].prompt

    async def test_session_history_is_woven_into_the_prompt(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        session = LearningSession(
            student_id="s1",
            history=[
                ConversationTurn(turn_index=0, role=ConversationRole.STUDENT, text="What is a numerator?"),
                ConversationTurn(turn_index=1, role=ConversationRole.TUTOR, text="It's the top number in a fraction."),
            ],
        )
        service = _service(fake_retrieval_provider, fake_llm)

        await service.tutor(TutorRequest(text="What about the denominator?"), session=session)

        prompt = fake_llm.received_requests[0].prompt
        assert "Conversation History" in prompt
        assert "What is a numerator?" in prompt
        assert "It's the top number in a fraction." in prompt

    async def test_history_respects_the_configured_limit(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        session = LearningSession(
            student_id="s1",
            history=[
                ConversationTurn(turn_index=i, role=ConversationRole.STUDENT, text=f"turn {i}")
                for i in range(10)
            ],
        )
        service = TutorService(
            AIOrchestrator(), fake_retrieval_provider, fake_llm, conversation_history_limit=2
        )

        await service.tutor(TutorRequest(text="latest question"), session=session)

        prompt = fake_llm.received_requests[0].prompt
        assert "turn 8" in prompt
        assert "turn 9" in prompt
        assert "turn 7" not in prompt

    async def test_metadata_records_the_session_id(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        session = LearningSession(student_id="s1")
        service = _service(fake_retrieval_provider, fake_llm)

        response = await service.tutor(TutorRequest(text="hi"), session=session)

        assert response.metadata["session_id"] == session.session_id

    async def test_metadata_session_id_is_none_without_a_session(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        service = _service(fake_retrieval_provider, fake_llm)

        response = await service.tutor(TutorRequest(text="hi"))

        assert response.metadata["session_id"] is None


class TestTokenCounting:
    async def test_prompt_tokens_estimated_is_recorded_in_metadata(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        service = _service(fake_retrieval_provider, fake_llm)

        response = await service.tutor(TutorRequest(text="What is a fraction?"))

        assert response.metadata["prompt_tokens_estimated"] > 0

    async def test_longer_prompts_estimate_more_tokens(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        service = _service(fake_retrieval_provider, fake_llm)

        short_response = await service.tutor(TutorRequest(text="hi"))
        long_response = await service.tutor(TutorRequest(text="x" * 500))

        assert long_response.metadata["prompt_tokens_estimated"] > short_response.metadata["prompt_tokens_estimated"]


class TestPromptValidation:
    async def test_raises_when_the_prompt_builder_produces_a_blank_prompt(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        class _BlankPromptBuilder:
            def build(self, context: object) -> str:
                return "   "

        service = TutorService(
            AIOrchestrator(), fake_retrieval_provider, fake_llm, prompt_builder=_BlankPromptBuilder()  # type: ignore[arg-type]
        )

        with pytest.raises(TutorPromptValidationError, match="empty"):
            await service.tutor(TutorRequest(text="hi"))

    async def test_raises_when_the_prompt_omits_the_students_question(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        class _NoQuestionPromptBuilder:
            def build(self, context: object) -> str:
                return "A prompt that forgot the question entirely."

        service = TutorService(
            AIOrchestrator(), fake_retrieval_provider, fake_llm, prompt_builder=_NoQuestionPromptBuilder()  # type: ignore[arg-type]
        )

        with pytest.raises(TutorPromptValidationError, match="question"):
            await service.tutor(TutorRequest(text="What is a fraction?"))

    async def test_valid_prompt_does_not_raise(
        self, fake_retrieval_provider: FakeRetrievalProvider, fake_llm: FakeLLM
    ) -> None:
        service = _service(fake_retrieval_provider, fake_llm)

        response = await service.tutor(TutorRequest(text="What is a fraction?"))

        assert response.answer
