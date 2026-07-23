"""
Shared fixtures for AI orchestration layer tests.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.knowledge.objects.factory import CKORepository
from app.knowledge.schemas.cko import CanonicalKnowledgeObject

CKO_SAMPLES_DIR = (
    Path(__file__).parent.parent.parent / "app" / "knowledge" / "objects" / "samples"
)


@pytest.fixture()
def sample_cko_for_ai_tests() -> CanonicalKnowledgeObject:
    """One real, validated CKO from the bundled knowledge-layer samples."""
    return CKORepository.from_directory(CKO_SAMPLES_DIR).list_all()[0]
