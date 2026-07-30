"""
CKO Metadata model.

Carries provenance, versioning, and lifecycle information that is
orthogonal to the educational content itself.  Every Canonical Knowledge
Object embeds exactly one ``CKOMetadata`` block.
"""

from datetime import UTC, datetime
from typing import Any, cast
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator, model_validator


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


class CKOMetadata(BaseModel):
    """
    Provenance and lifecycle metadata attached to every CKO.

    Fields
    ------
    id:            Globally unique identifier (UUID4 by default).
    version:       Semantic version string of this CKO revision.
    schema_version: The CKO schema version used to validate this object.
    status:        Publication lifecycle state.
    created_at:    UTC timestamp when this record was first created.
    updated_at:    UTC timestamp of the most recent update.
    created_by:    Author or system identifier.
    source:        Original document / URL this content was derived from.
    source_page:   Page or section reference within the source.
    curriculum_code: Official NCDC curriculum code, if assigned.
    curriculum_version_id: Optional reference to a CurriculumVersion.version_id
                   (see versioning.py). Unset on CKOs predating versioning.
    tags:          Free-form labels for search and filtering.
    language:      BCP-47 language code of the primary content.
    is_verified:   Whether a subject-matter expert has reviewed this object.
    extra:         Arbitrary extension fields for future use.
    """

    model_config = {"frozen": False, "str_strip_whitespace": True}

    id: str = Field(
        default_factory=lambda: str(uuid4()),
        description="Globally unique identifier for this CKO.",
    )
    version: str = Field(
        default="1.0.0",
        description="Semantic version (MAJOR.MINOR.PATCH) of this CKO revision.",
        pattern=r"^\d+\.\d+\.\d+$",
    )
    schema_version: str = Field(
        default="1.0.0",
        description="Version of the CKO schema used to validate this object.",
        pattern=r"^\d+\.\d+\.\d+$",
    )
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)
    created_by: str = Field(
        default="ueie-system",
        min_length=1,
        description="Author or system that created this record.",
    )
    source: str | None = Field(
        default=None,
        description="Source document title or URL.",
    )
    source_page: str | None = Field(
        default=None,
        description="Page, section, or chapter reference within the source.",
    )
    curriculum_code: str | None = Field(
        default=None,
        description="Official NCDC curriculum code, e.g. 'P5-MTH-001'.",
    )
    curriculum_version_id: str | None = Field(
        default=None,
        description=(
            "References CurriculumVersion.version_id (see "
            "app.knowledge.schemas.versioning) — the specific dated, "
            "authority-issued curriculum release this CKO was authored "
            "against. Optional for backward compatibility: CKOs created "
            "before curriculum versioning existed leave this unset."
        ),
    )
    tags: list[str] = Field(
        default_factory=list,
        description="Free-form labels used for search and filtering.",
    )
    language: str = Field(
        default="en",
        description="BCP-47 language code of the primary content.",
    )
    is_verified: bool = Field(
        default=False,
        description="True when a subject-matter expert has reviewed this object.",
    )
    extra: dict[str, Any] = Field(
        default_factory=dict,
        description="Extension fields for future schema additions.",
    )

    @field_validator("version", "schema_version", mode="before")
    @classmethod
    def _normalise_version(cls, v: Any) -> str:
        """Accept bare integers like '1' and expand them to '1.0.0'."""
        s = str(v).strip()
        if s.isdigit():
            return f"{s}.0.0"
        return s

    @field_validator("tags", mode="before")
    @classmethod
    def _deduplicate_tags(cls, v: Any) -> list[str]:
        if isinstance(v, list):
            seen: set[str] = set()
            result: list[str] = []
            for tag in v:
                t = str(tag).strip().lower()
                if t and t not in seen:
                    seen.add(t)
                    result.append(t)
            return result
        return cast(list[str], v)

    @model_validator(mode="after")
    def _updated_not_before_created(self) -> "CKOMetadata":
        if self.updated_at < self.created_at:
            raise ValueError(
                f"updated_at ({self.updated_at}) must not be earlier than "
                f"created_at ({self.created_at})."
            )
        return self
