"""
BaseContextBuilder — abstract contract for assembling an
OrchestrationContext from an AIRequest.

No retrieval happens here. ``ContextBuilder`` deterministically assembles
student/curriculum/conversation metadata already present on the request;
``retrieved_ckos`` is accepted as an optional parameter so a future caller
that *has* already run retrieval can pass results through, but nothing in
this package calls the Retrieval Layer itself (see the package README).
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.ai.models.models import AIRequest, OrchestrationContext
from app.knowledge.repository.models.models import SearchFilter
from app.retrieval.models.models import RetrievedItem


class BaseContextBuilder(ABC):
    """Abstract base class for context builders."""

    @abstractmethod
    def build(
        self,
        request: AIRequest,
        *,
        retrieved_ckos: list[RetrievedItem] | None = None,
    ) -> OrchestrationContext:
        """
        Assemble an ``OrchestrationContext`` for *request*.

        Args:
            request: The inbound request being planned for.
            retrieved_ckos: Already-retrieved CKOs, if a caller ran
                retrieval before calling this builder. Defaults to an
                empty list — no retrieval is performed here.
        """
        ...


class ContextBuilder(BaseContextBuilder):
    """
    Deterministically assembles an ``OrchestrationContext`` from an
    ``AIRequest``'s own fields — no external calls, no retrieval, no LLM.
    """

    def build(
        self,
        request: AIRequest,
        *,
        retrieved_ckos: list[RetrievedItem] | None = None,
    ) -> OrchestrationContext:
        return OrchestrationContext(
            request=request,
            student=request.student,
            conversation=request.conversation,
            curriculum_filter=self._build_curriculum_filter(request),
            retrieved_ckos=list(retrieved_ckos) if retrieved_ckos else [],
        )

    @staticmethod
    def _build_curriculum_filter(request: AIRequest) -> SearchFilter | None:
        """
        Build a ``SearchFilter`` scoping a future retrieval call to this
        request's curriculum placement — or ``None`` if the request carries
        no curriculum-scoping information at all.
        """
        if (
            request.subject_area is None
            and request.topic_code is None
            and request.curriculum_version_id is None
            and request.student.grade_or_year is None
            and request.student.education_level is None
        ):
            return None

        return SearchFilter(
            subject_area=request.subject_area,
            education_level=request.student.education_level,
            grade_or_year=request.student.grade_or_year,
            topic_code=request.topic_code,
            curriculum_version_id=request.curriculum_version_id,
        )
