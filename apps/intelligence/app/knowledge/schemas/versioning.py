"""
Curriculum versioning — models representing dated, authority-issued releases
of a curriculum framework.

Relationship to ``curriculum.py``
----------------------------------
``Curriculum`` (in ``curriculum.py``) is the framework itself — e.g. "Uganda
Primary School Curriculum". ``CurriculumVersion`` (here) is one dated,
versioned *release* of that framework, issued by a named authority. A single
``Curriculum.code`` may have many ``CurriculumVersion`` records over time as
NCDC revises a syllabus or UNEB updates an assessment standard.

Backward compatibility
-----------------------
``CanonicalKnowledgeObject.metadata.curriculum_version_id`` (see
``metadata.py``) optionally references a ``CurriculumVersion.version_id``.
The field is optional precisely so that every CKO created before curriculum
versioning existed — including the five bundled sample fixtures — continues
to validate unchanged. New CKOs are expected to set it; nothing in this
schema or in ``CKOValidator`` requires it.
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field, model_validator


class CurriculumAuthority(StrEnum):
    """The body that issued a curriculum version."""

    NCDC = "ncdc"  # National Curriculum Development Centre — syllabi, schemes of work
    UNEB = "uneb"  # Uganda National Examinations Board — assessment standards, past papers
    OTHER = "other"


class VersionStatus(StrEnum):
    """Lifecycle state of a curriculum version."""

    DRAFT = "draft"
    ACTIVE = "active"
    SUPERSEDED = "superseded"
    ARCHIVED = "archived"


class CurriculumVersion(BaseModel):
    """
    One dated, versioned release of a curriculum framework.

    Design principles
    ------------------
    - **Immutable**: a published version's facts never change; a revision is
      a *new* ``CurriculumVersion`` that references the old one via
      ``supersedes_version_id``, not a mutation of the old record.
    - **Resolvable by date**: ``is_effective_on()`` lets callers ask "which
      version applied on this date" without needing to know status labels.
    - **Chainable**: ``supersedes_version_id`` links versions into a history
      so a CKO referencing an old, now-superseded version can still have
      that reference resolved and explained (see
      ``CurriculumVersionRegistry.history_of``).
    """

    model_config = {"frozen": True, "str_strip_whitespace": True}

    version_id: str = Field(
        ...,
        min_length=1,
        max_length=64,
        description="Globally unique identifier for this release, e.g. 'UG-PRI-2018-r2'.",
    )
    curriculum_code: str = Field(
        ...,
        min_length=1,
        max_length=32,
        description="References Curriculum.code — the framework this is a version of.",
    )
    authority: CurriculumAuthority = Field(
        ...,
        description="Issuing body for this version (NCDC or UNEB).",
    )
    version: str = Field(
        default="1.0.0",
        pattern=r"^\d+\.\d+\.\d+$",
        description="Semantic version (MAJOR.MINOR.PATCH) of this release.",
    )
    status: VersionStatus = Field(
        default=VersionStatus.ACTIVE,
        description="Lifecycle state of this version.",
    )
    effective_from: date = Field(
        ...,
        description="Date this version took effect.",
    )
    effective_until: date | None = Field(
        default=None,
        description="Date this version stopped being effective. None = still open-ended.",
    )
    supersedes_version_id: str | None = Field(
        default=None,
        description="version_id of the release this one replaces, if any.",
    )
    notes: str | None = Field(
        default=None,
        max_length=2000,
        description="Free-text context — e.g. what changed from the previous version.",
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Extension fields for future use.",
    )

    @model_validator(mode="after")
    def _effective_until_not_before_from(self) -> CurriculumVersion:
        if self.effective_until is not None and self.effective_until < self.effective_from:
            raise ValueError(
                f"effective_until ({self.effective_until}) must not be before "
                f"effective_from ({self.effective_from})."
            )
        return self

    @model_validator(mode="after")
    def _cannot_supersede_itself(self) -> CurriculumVersion:
        if self.supersedes_version_id is not None and self.supersedes_version_id == self.version_id:
            raise ValueError(f"CurriculumVersion '{self.version_id}' cannot supersede itself.")
        return self

    @property
    def is_open_ended(self) -> bool:
        """True when this version has no declared end date."""
        return self.effective_until is None

    def is_effective_on(self, as_of: date) -> bool:
        """True if this version was/is the effective release on *as_of*."""
        if as_of < self.effective_from:
            return False
        if self.effective_until is not None and as_of > self.effective_until:
            return False
        return True
