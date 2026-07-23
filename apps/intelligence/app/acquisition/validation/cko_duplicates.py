"""
BaseCKODuplicateDetector — abstract contract for detecting whether a newly
generated ``CanonicalKnowledgeObject`` duplicates one already known
(elsewhere in the same document, or already stored in the Knowledge
Repository).

Distinct from ``app.acquisition.validation.duplicates`` (``ChecksumDuplicateDetector``,
which compares raw *file* checksums during upload validation, before
extraction ever runs): this module compares *generated content* —
exact-checksum duplicates (two CKOs with byte-identical retrieval text)
and near-duplicates (similar but not identical text, via stdlib
``difflib`` — no new dependency, no embeddings, no LLM call; kept
deliberately simple for an MVP-scale repository).
"""

from __future__ import annotations

import hashlib
from abc import ABC, abstractmethod
from difflib import SequenceMatcher
from typing import Literal

from pydantic import BaseModel, Field

from app.knowledge.schemas.cko import CanonicalKnowledgeObject

DEFAULT_NEAR_DUPLICATE_THRESHOLD = 0.85


def compute_content_checksum(cko: CanonicalKnowledgeObject) -> str:
    """SHA-256 hex digest of a CKO's retrieval text — its content fingerprint."""
    return hashlib.sha256(cko.to_retrieval_text().encode("utf-8")).hexdigest()


class CKODuplicateFinding(BaseModel):
    """One duplicate/near-duplicate match found for a candidate CKO."""

    model_config = {"frozen": True}

    candidate_cko_id: str
    matched_cko_id: str
    kind: Literal["exact_checksum", "near_duplicate"]
    similarity: float = Field(..., ge=0.0, le=1.0)


class BaseCKODuplicateDetector(ABC):
    """Abstract contract: check one candidate CKO against a set of already-known CKOs."""

    @abstractmethod
    def find_duplicate(
        self, candidate: CanonicalKnowledgeObject, existing: list[CanonicalKnowledgeObject]
    ) -> CKODuplicateFinding | None:
        """Return the strongest duplicate match for *candidate* within *existing*, or ``None``."""
        ...


class ContentSimilarityDuplicateDetector(BaseCKODuplicateDetector):
    """
    Checks a candidate CKO's content against a list of existing CKOs.

    Exact checksum matches (identical retrieval text) always win over
    near-duplicates. Near-duplicates are found via ``difflib.SequenceMatcher``
    ratio against *near_duplicate_threshold* — a simple, dependency-free
    similarity measure appropriate for an MVP-scale repository; a future
    milestone could swap in embedding-based similarity behind this same
    interface without changing callers.
    """

    def __init__(self, near_duplicate_threshold: float = DEFAULT_NEAR_DUPLICATE_THRESHOLD) -> None:
        self._threshold = near_duplicate_threshold

    def find_duplicate(
        self, candidate: CanonicalKnowledgeObject, existing: list[CanonicalKnowledgeObject]
    ) -> CKODuplicateFinding | None:
        candidate_text = candidate.to_retrieval_text()
        candidate_checksum = compute_content_checksum(candidate)

        best: CKODuplicateFinding | None = None
        for other in existing:
            if other.cko_id == candidate.cko_id:
                continue

            if compute_content_checksum(other) == candidate_checksum:
                return CKODuplicateFinding(
                    candidate_cko_id=candidate.cko_id,
                    matched_cko_id=other.cko_id,
                    kind="exact_checksum",
                    similarity=1.0,
                )

            ratio = SequenceMatcher(None, candidate_text, other.to_retrieval_text()).ratio()
            if ratio >= self._threshold and (best is None or ratio > best.similarity):
                best = CKODuplicateFinding(
                    candidate_cko_id=candidate.cko_id,
                    matched_cko_id=other.cko_id,
                    kind="near_duplicate",
                    similarity=ratio,
                )

        return best
