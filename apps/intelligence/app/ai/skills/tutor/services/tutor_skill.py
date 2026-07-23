"""
TutorSkill — adapts TutorService to the generic BaseSkill contract
(``app.ai.skills.base``), for callers that already hold an
``OrchestrationContext`` (i.e. ``AIOrchestrator.plan()`` already ran
centrally) and want to dispatch by the ``SkillRegistry``-registered skill
name rather than calling ``TutorService.tutor()`` directly.

``TutorService.tutor(TutorRequest)`` remains the primary, recommended
entry point for direct callers — it owns the full flow end to end,
including its own ``AIOrchestrator.plan()`` call. This adapter
reconstructs a ``TutorRequest`` from the given context and delegates to
it, which means ``plan()`` runs a second time inside ``TutorService``
(once by whatever produced the ``OrchestrationContext`` this method
receives, once again inside ``TutorService``). That is an accepted,
disclosed simplification: ``plan()`` is a cheap, pure, side-effect-free
computation with no I/O, so calling it twice for one request has no
correctness cost — see the package README.
"""

from __future__ import annotations

from app.ai.models.models import OrchestrationContext
from app.ai.routing.enums import Intent
from app.ai.skills.base import BaseSkill
from app.ai.skills.registry import SkillRegistry
from app.ai.skills.tutor.models.models import TutorRequest, TutorResponse
from app.ai.skills.tutor.services.tutor_service import TutorService


class TutorSkill(BaseSkill):
    def __init__(self, tutor_service: TutorService) -> None:
        self._service = tutor_service

    @property
    def name(self) -> str:
        return SkillRegistry.skill_name_for(Intent.TUTOR)

    @property
    def intent(self) -> Intent:
        return Intent.TUTOR

    async def execute(self, context: OrchestrationContext) -> TutorResponse:
        request = TutorRequest(
            text=context.request.text,
            student_id=context.student.student_id,
            conversation_id=context.conversation.conversation_id,
            subject_area=context.request.subject_area,
            topic_code=context.request.topic_code,
            grade_or_year=context.student.grade_or_year,
            education_level=context.student.education_level,
            curriculum_version_id=context.request.curriculum_version_id,
        )
        return await self._service.tutor(request)
