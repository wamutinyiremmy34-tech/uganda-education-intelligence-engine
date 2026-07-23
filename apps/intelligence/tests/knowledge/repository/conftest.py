"""
Shared fixtures for Knowledge Repository tests.

``repository`` is parametrized across both backends so the bulk of the test
suite (CRUD, duplicate detection, validation, search) runs identically
against ``InMemoryKnowledgeRepository`` and ``FilesystemKnowledgeRepository``
— proving the two are genuinely interchangeable via the shared
``KnowledgeRepository`` interface, not just superficially similar.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.knowledge.objects.factory import CKORepository
from app.knowledge.repository.filesystem.repository import FilesystemKnowledgeRepository
from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.knowledge.repository.memory.repository import InMemoryKnowledgeRepository
from app.knowledge.schemas.cko import CanonicalKnowledgeObject

SAMPLES_DIR = (
    Path(__file__).parent.parent.parent.parent / "app" / "knowledge" / "objects" / "samples"
)


@pytest.fixture()
def sample_ckos() -> list[CanonicalKnowledgeObject]:
    """All 5 bundled knowledge-layer sample CKOs, freshly loaded."""
    return CKORepository.from_directory(SAMPLES_DIR).list_all()


@pytest.fixture()
def one_cko(sample_ckos: list[CanonicalKnowledgeObject]) -> CanonicalKnowledgeObject:
    """The Mathematics P5 Fractions sample — used wherever any single valid CKO will do."""
    return next(c for c in sample_ckos if c.subject.subject_area.value == "mathematics")


@pytest.fixture(params=["memory", "filesystem"])
def repository(request: pytest.FixtureRequest, tmp_path: Path) -> KnowledgeRepository:
    """A fresh, empty repository — parametrized across both backends."""
    if request.param == "memory":
        return InMemoryKnowledgeRepository()
    return FilesystemKnowledgeRepository(tmp_path / "cko-store")
