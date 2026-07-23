"""
knowledge.schemas — public re-exports.

Import from here rather than from the submodules directly so that
internal reorganisation never breaks external consumers.

Usage::

    from app.knowledge.schemas import CanonicalKnowledgeObject, CKOMetadata
"""

from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.schemas.content import AssessmentItem, KnowledgeContent
from app.knowledge.schemas.curriculum import (
    Competency,
    Curriculum,
    EducationLevelInfo,
    LearningOutcome,
    Subject,
    Topic,
)
from app.knowledge.schemas.enums import (
    AssessmentItemType,
    CKOStatus,
    CompetencyType,
    ContentType,
    DifficultyLevel,
    EducationLevel,
    Language,
    SubjectArea,
)
from app.knowledge.schemas.metadata import CKOMetadata
from app.knowledge.schemas.versioning import (
    CurriculumAuthority,
    CurriculumVersion,
    VersionStatus,
)

__all__ = [
    # Root
    "CanonicalKnowledgeObject",
    # Content
    "AssessmentItem",
    "KnowledgeContent",
    # Curriculum
    "Competency",
    "Curriculum",
    "EducationLevelInfo",
    "LearningOutcome",
    "Subject",
    "Topic",
    # Metadata
    "CKOMetadata",
    # Versioning
    "CurriculumAuthority",
    "CurriculumVersion",
    "VersionStatus",
    # Enums
    "AssessmentItemType",
    "CKOStatus",
    "CompetencyType",
    "ContentType",
    "DifficultyLevel",
    "EducationLevel",
    "Language",
    "SubjectArea",
]
