"""
CBTSkill — adapts CBTService to the generic BaseSkill contract
(``app.ai.skills.base``), mirroring
``app.ai.skills.tutor.services.tutor_skill.TutorSkill`` — the second
concrete ``BaseSkill`` implementation in the codebase.

``AIRequest``/``OrchestrationContext`` carry no fields for
``num_questions``/``difficulty``/``question_types`` (they were designed
for conversational skills, not test generation) — this adapter defaults
them (10 questions, any difficulty, any question type) rather than
inventing new fields on the shared request model for one skill.
``CBTService.generate(CBTRequest)`` remains the primary entry point for
callers that need to control those options — see
``app/api/dependencies/cbt.py``.
"""

from __future__ import annotations

from app.ai.models.models import OrchestrationContext
from app.ai.routing.enums import Intent
from app.ai.skills.base import BaseSkill
from app.ai.skills.cbt.models.models import CBTRequest, CBTResponse
from app.ai.skills.cbt.services.cbt_service import CBTService
from app.ai.skills.registry import SkillRegistry

_DEFAULT_NUM_QUESTIONS = 10


class CBTSkill(BaseSkill):
    def __init__(self, cbt_service: CBTService) -> None:
        self._service = cbt_service

    @property
    def name(self) -> str:
        return SkillRegistry.skill_name_for(Intent.CBT)

    @property
    def intent(self) -> Intent:
        return Intent.CBT

    async def execute(self, context: OrchestrationContext) -> CBTResponse:
        if context.request.subject_area is None:
            raise ValueError("CBTSkill requires AIRequest.subject_area to be set.")

        request = CBTRequest(
            subject_area=context.request.subject_area,
            topic_code=context.request.topic_code,
            grade_or_year=context.student.grade_or_year,
            education_level=context.student.education_level,
            curriculum_version_id=context.request.curriculum_version_id,
            num_questions=_DEFAULT_NUM_QUESTIONS,
        )
        return self._service.generate(request)
