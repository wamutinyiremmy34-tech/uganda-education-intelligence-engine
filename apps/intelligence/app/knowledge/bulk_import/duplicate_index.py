"""
DuplicateIndex — duplicate detection for the Bulk JSON Import Engine.

Deliberately does *not* reuse
``app.acquisition.validation.cko_duplicates.ContentSimilarityDuplicateDetector``:
that detector's fuzzy (``difflib``) near-duplicate matching compares a
candidate against every other CKO it's given, an O(n) cost per candidate
appropriate for the handful of CKOs generated from one uploaded document,
not for bulk-importing thousands of files (O(n^2) total). This module does
reuse ``compute_content_checksum`` from that same module — an O(1)-per-CKO
SHA-256 fingerprint — for exact content-identity checks.

Three layers, cheapest first:
  1. ``cko_id`` collision — ``repository.exists()``, O(1), always checked.
  2. In-batch content-hash collision — an in-memory dict built incrementally
     as files stream through, zero repository scan, always checked.
  3. Whole-repository content-hash collision (catches a content-identical
     CKO authored under a different, unrelated ``cko_id``) — **opt-in**
     only (``deep_scan=True``), since it requires reading and hashing
     every already-stored CKO once up front
     (``FilesystemKnowledgeRepository.list()`` fully parses every stored
     file on every call — real cost at "tens of thousands of existing
     CKOs" scale, not something to pay by default on every import run).
"""

from __future__ import annotations

from app.acquisition.validation.cko_duplicates import compute_content_checksum
from app.knowledge.repository.interfaces.repository import KnowledgeRepository
from app.knowledge.schemas.cko import CanonicalKnowledgeObject


class DuplicateIndex:
    """Tracks seen CKO ids/content-checksums for one import run and flags duplicates."""

    def __init__(self, repository: KnowledgeRepository, *, deep_scan: bool = False) -> None:
        self._repository = repository
        self._batch_checksums: dict[str, str] = {}
        self._existing_checksums: dict[str, str] | None = None
        if deep_scan:
            self._existing_checksums = {
                compute_content_checksum(cko): cko.cko_id for cko in repository.list()
            }

    def check(self, cko: CanonicalKnowledgeObject) -> str | None:
        """
        Return a human-readable duplicate reason if *cko* duplicates
        something already known, else ``None`` and record it as seen for
        the rest of this run.
        """
        if self._repository.exists(cko.cko_id):
            return f"cko_id '{cko.cko_id}' already exists in the repository"

        checksum = compute_content_checksum(cko)

        if checksum in self._batch_checksums:
            return f"content-identical to '{self._batch_checksums[checksum]}' earlier in this import"

        if self._existing_checksums is not None and checksum in self._existing_checksums:
            return f"content-identical to already-stored '{self._existing_checksums[checksum]}'"

        self._batch_checksums[checksum] = cko.cko_id
        return None
