"""
Knowledge Repository data models: the stored-record envelope, the search
filter, and the shared, deterministic filtering function every repository
implementation uses.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, datetime

from pydantic import BaseModel, Field

from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.schemas.enums import EducationLevel, SubjectArea


def utcnow() -> datetime:
    """Current UTC time — the single place repository timestamps come from."""
    return datetime.now(tz=UTC)


class CKORecord(BaseModel):
    """
    A ``CanonicalKnowledgeObject`` as stored by a ``KnowledgeRepository``,
    plus repository-level bookkeeping.

    Distinct from ``CKOMetadata.created_at``/``updated_at`` (which describe
    the CKO's own authoring lifecycle): ``stored_at``/``updated_at`` here
    describe when the *repository* first persisted this record and when it
    was last written, independent of anything the CKO's author set.
    """

    model_config = {"frozen": True}

    cko: CanonicalKnowledgeObject
    stored_at: datetime = Field(..., description="When this record was first saved.")
    updated_at: datetime = Field(..., description="When this record was last written.")
    storage_version: int = Field(
        default=1,
        ge=1,
        description="Incremented on every update() call — a simple optimistic-locking-friendly counter.",
    )


class SearchFilter(BaseModel):
    """
    A structured, deterministic filter over stored CKOs.

    Every set field must match; unset (``None``) fields are ignored. No
    field here does anything beyond an equality check — there is no
    fuzzy/semantic matching in this repository (see the README's "Future
    vector integration" section for where that eventually plugs in).
    """

    model_config = {"str_strip_whitespace": True}

    subject_area: SubjectArea | None = Field(default=None)
    education_level: EducationLevel | None = Field(default=None)
    grade_or_year: str | None = Field(default=None, description="e.g. 'P5', 'S1' — matches Subject.education_level.grade_or_year.")
    topic_code: str | None = Field(default=None)
    curriculum_version_id: str | None = Field(default=None, description="Matches CKOMetadata.curriculum_version_id.")
    document_source: str | None = Field(default=None, description="Matches CKOMetadata.source exactly.")

    def matches(self, cko: CanonicalKnowledgeObject) -> bool:
        """True if *cko* satisfies every field this filter has set."""
        if self.subject_area is not None and cko.subject.subject_area != self.subject_area:
            return False
        if (
            self.education_level is not None
            and cko.subject.education_level.level != self.education_level
        ):
            return False
        if (
            self.grade_or_year is not None
            and cko.subject.education_level.grade_or_year != self.grade_or_year
        ):
            return False
        if self.topic_code is not None and cko.topic.code != self.topic_code:
            return False
        if (
            self.curriculum_version_id is not None
            and cko.metadata.curriculum_version_id != self.curriculum_version_id
        ):
            return False
        if self.document_source is not None and cko.metadata.source != self.document_source:
            return False
        return True

    @property
    def is_empty(self) -> bool:
        """True when no field is set — matches every CKO."""
        return self == SearchFilter()


def filter_ckos(
    ckos: Iterable[CanonicalKnowledgeObject], filters: SearchFilter
) -> list[CanonicalKnowledgeObject]:
    """
    Apply *filters* to *ckos*, preserving order.

    The single shared implementation every ``KnowledgeRepository`` uses for
    ``search()`` (and, in turn, every ``find_by_*`` convenience method) —
    defined once here so the in-memory and filesystem backends can never
    drift into inconsistent filtering semantics.
    """
    return [cko for cko in ckos if filters.matches(cko)]
