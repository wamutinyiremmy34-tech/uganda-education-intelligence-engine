"""
Exception hierarchy for the Bulk JSON Import Engine.

Distinct from ``app.knowledge.repository.exceptions`` (repository-level
failures like ``DuplicateCKOError``): these are import-pipeline-level
failures, either per-item (caught and recorded, never abort a run) or
whole-run (resource-exhaustion guards, do abort a run).
"""

from __future__ import annotations


class BulkImportError(Exception):
    """Base class for every error raised by the Bulk JSON Import Engine."""


class BulkImportItemError(BulkImportError):
    """
    One source item (a file, or one ZIP entry) could not be parsed into a
    valid ``CanonicalKnowledgeObject``.

    Raised by ``validation.parse_and_validate_cko`` for malformed JSON,
    non-UTF-8 bytes, or JSON that fails CKO schema validation — always
    caught by the orchestrator and recorded as ``ImportOutcome.INVALID``,
    never aborts the rest of the run.
    """

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


class ZipSlipError(BulkImportItemError):
    """
    Raised for a single ZIP entry whose path would escape the extraction
    root (a directory-traversal / "zip slip" attempt) — a per-entry
    problem, recorded as ``ImportOutcome.INVALID`` for that one entry, not
    a whole-run abort.
    """


class ImportSizeLimitExceededError(BulkImportError):
    """
    Raised when a ZIP archive exceeds a configured resource-exhaustion
    guard (total uncompressed size, entry count, or per-entry compression
    ratio) — unlike ``BulkImportItemError``, this aborts the whole run,
    since it protects the process itself rather than flagging one bad
    file. Translated to HTTP 413 at the route.
    """
