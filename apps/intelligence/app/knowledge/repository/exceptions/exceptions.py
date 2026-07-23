"""
Knowledge Repository exception hierarchy.

Every repository-level failure a caller might need to handle distinctly is
its own exception type, all rooted in ``KnowledgeRepositoryError`` so a
caller that doesn't care about the distinction can catch just that one base
class.
"""

from __future__ import annotations


class KnowledgeRepositoryError(Exception):
    """Base class for every error raised by the Knowledge Repository."""


class DuplicateCKOError(KnowledgeRepositoryError):
    """Raised by ``save()`` when a CKO with the same id already exists."""

    def __init__(self, cko_id: str) -> None:
        self.cko_id = cko_id
        super().__init__(f"CKO '{cko_id}' already exists in the repository.")


class CKONotFoundError(KnowledgeRepositoryError):
    """Raised by ``update()`` when the CKO being updated does not exist."""

    def __init__(self, cko_id: str) -> None:
        self.cko_id = cko_id
        super().__init__(f"CKO '{cko_id}' was not found in the repository.")


class CKOValidationError(KnowledgeRepositoryError):
    """
    Raised by ``save()``/``update()`` when a CKO fails ``CKOValidator``'s
    rules.

    Carries the full list of violations (mirroring how ``CKOValidator`` and
    ``GenerationValidator`` report errors elsewhere in the knowledge layer)
    rather than only the first one encountered.
    """

    def __init__(self, cko_id: str, errors: list[str]) -> None:
        self.cko_id = cko_id
        self.errors = errors
        bullet_list = "\n".join(f"  • {e}" for e in errors)
        super().__init__(
            f"CKO '{cko_id}' failed validation ({len(errors)} error(s)):\n{bullet_list}"
        )


class RepositoryIOError(KnowledgeRepositoryError):
    """
    Raised by the filesystem repository when reading or writing a stored
    record fails — a missing/corrupt file, a permission error, or a file
    whose contents are not a valid ``CKORecord``.
    """
