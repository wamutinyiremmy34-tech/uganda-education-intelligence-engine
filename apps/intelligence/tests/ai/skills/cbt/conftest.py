"""
Shared fixtures for CBT Skill tests.

Reuses ``FakeRetrievalProvider`` from the Tutor Skill's own test suite
(``tests.ai.skills.tutor.conftest``) — the same double, not a duplicate —
and the bundled, real CKO sample fixtures for a CKO with a mix of
assessment item types/difficulties (``cko-mth-p5-001``: two multiple-choice
questions plus one true/false question).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.knowledge.objects.factory import CKORepository
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.schemas.enums import SubjectArea
from tests.ai.skills.tutor.conftest import FakeRetrievalProvider

CKO_SAMPLES_DIR = Path(__file__).parent.parent.parent.parent.parent / "app" / "knowledge" / "objects" / "samples"


@pytest.fixture()
def mathematics_cko_with_assessment_items() -> CanonicalKnowledgeObject:
    """The bundled mathematics sample CKO — three real assessment items (2 MC, 1 true/false)."""
    samples = CKORepository.from_directory(CKO_SAMPLES_DIR).list_all()
    return next(cko for cko in samples if cko.subject.subject_area == SubjectArea.MATHEMATICS)


@pytest.fixture()
def fake_retrieval_provider() -> FakeRetrievalProvider:
    return FakeRetrievalProvider()
