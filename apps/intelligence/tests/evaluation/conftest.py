"""
Shared pytest fixtures for evaluation framework tests.
"""

from pathlib import Path

import pytest

from app.knowledge.objects.factory import CKORepository
from app.knowledge.schemas.cko import CanonicalKnowledgeObject

CKO_SAMPLES_DIR = (
    Path(__file__).parent.parent.parent / "app" / "knowledge" / "objects" / "samples"
)


@pytest.fixture()
def source_cko() -> CanonicalKnowledgeObject:
    """One real, validated CKO from the bundled knowledge-layer samples."""
    repo = CKORepository.from_directory(CKO_SAMPLES_DIR)
    return repo.list_all()[0]
