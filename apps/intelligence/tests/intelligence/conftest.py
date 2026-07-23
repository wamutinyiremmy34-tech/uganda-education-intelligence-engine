"""Shared fixtures for Educational Intelligence Layer tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.knowledge.objects.factory import CKORepository
from app.knowledge.repository.memory.repository import InMemoryKnowledgeRepository
from app.knowledge.schemas.cko import CanonicalKnowledgeObject

CKO_SAMPLES_DIR = Path(__file__).parent.parent.parent / "app" / "knowledge" / "objects" / "samples"


@pytest.fixture()
def sample_ckos() -> list[CanonicalKnowledgeObject]:
    """The bundled, real CKO sample fixtures (5 subjects, each with real competencies/topics)."""
    return CKORepository.from_directory(CKO_SAMPLES_DIR).list_all()


@pytest.fixture()
def knowledge_repository(sample_ckos: list[CanonicalKnowledgeObject]) -> InMemoryKnowledgeRepository:
    repository = InMemoryKnowledgeRepository()
    for cko in sample_ckos:
        repository.save(cko)
    return repository
