"""
knowledge — top-level package re-exports.

Provides single-import access to the most commonly used CKO types.

Usage::

    from app.knowledge import CanonicalKnowledgeObject, CKOBuilder, CKOValidator
"""

from app.knowledge.generator.generator import CKOGenerator, DocumentGenerationResult
from app.knowledge.objects.factory import CKOBuilder, CKORepository
from app.knowledge.repository.filesystem.repository import FilesystemKnowledgeRepository
from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.knowledge.repository.memory.repository import InMemoryKnowledgeRepository
from app.knowledge.repository.services.repository_service import KnowledgeRepositoryService
from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.schemas.versioning import (
    CurriculumAuthority,
    CurriculumVersion,
    VersionStatus,
)
from app.knowledge.services.knowledge_service import KnowledgeService
from app.knowledge.validators.registry import CKOValidator
from app.knowledge.versioning.registry import CurriculumVersionRegistry

__all__ = [
    "CanonicalKnowledgeObject",
    "CKOBuilder",
    "CKORepository",
    "CKOValidator",
    "CKOGenerator",
    "DocumentGenerationResult",
    "KnowledgeService",
    "CurriculumAuthority",
    "CurriculumVersion",
    "VersionStatus",
    "CurriculumVersionRegistry",
    "KnowledgeRepository",
    "InMemoryKnowledgeRepository",
    "FilesystemKnowledgeRepository",
    "KnowledgeRepositoryService",
]
