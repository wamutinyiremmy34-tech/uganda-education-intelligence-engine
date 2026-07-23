"""
BaseExtractor — abstract contract for all document format extractors.

Every extractor receives a filesystem path and returns an ``ExtractionResult``
regardless of success or failure.  Extractors NEVER raise — they capture
exceptions internally and reflect them through ``ExtractionResult.errors``.

Single Responsibility: one extractor handles one file format.
Open/Closed: new formats are added by subclassing, not by modifying this file.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from app.pipeline.models import DocumentFormat, ExtractionResult


class BaseExtractor(ABC):
    """
    Abstract base class for document format extractors.

    Subclasses MUST implement:
        - ``supported_format``  — the ``DocumentFormat`` this extractor handles
        - ``_extract``          — the actual extraction logic; may raise freely,
                                  the base ``extract()`` wrapper catches all errors

    Subclasses SHOULD NOT override ``extract()`` directly.
    """

    # ── Contract ───────────────────────────────────────────────────────────────

    @property
    @abstractmethod
    def supported_format(self) -> DocumentFormat:
        """The document format this extractor handles."""
        ...

    @abstractmethod
    def _extract(self, path: Path) -> ExtractionResult:
        """
        Perform the actual extraction.

        Args:
            path: Resolved, validated path to the source file.

        Returns:
            An ``ExtractionResult`` with status SUCCESS or PARTIAL.

        Raises:
            Any exception — all are caught by the public ``extract()`` wrapper.
        """
        ...

    # ── Public interface ───────────────────────────────────────────────────────

    def extract(self, path: Path | str) -> ExtractionResult:
        """
        Extract content from *path*, always returning an ``ExtractionResult``.

        Handles:
        - Path normalisation and existence checks
        - Wrapping any ``_extract`` exception into a FAILED result
        """
        from app.pipeline.models import ExtractionStatus

        resolved = Path(path).resolve()
        source_str = str(resolved)

        if not resolved.exists():
            return ExtractionResult(
                status=ExtractionStatus.FAILED,
                source_path=source_str,
                errors=[f"File not found: {source_str}"],
            )

        if not resolved.is_file():
            return ExtractionResult(
                status=ExtractionStatus.FAILED,
                source_path=source_str,
                errors=[f"Path is not a file: {source_str}"],
            )

        try:
            return self._extract(resolved)
        except Exception as exc:  # noqa: BLE001
            return ExtractionResult(
                status=ExtractionStatus.FAILED,
                source_path=source_str,
                errors=[f"{type(exc).__name__}: {exc}"],
            )

    # ── Helpers available to subclasses ───────────────────────────────────────

    @staticmethod
    def _make_title_from_path(path: Path) -> str:
        """Derive a human-readable title from the filename stem."""
        return path.stem.replace("_", " ").replace("-", " ").title()
