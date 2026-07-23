"""
BaseUploadValidator — abstract contract for validating an already-computed
``UploadedDocument`` before it proceeds to extraction.

Distinct from ``app.knowledge.validators.CKOValidator`` (structural CKO
correctness, runs during generation) and
``app.knowledge.generator.validator.GenerationValidator`` — this validates
the *uploaded file itself* (size, format), long before any CKO exists.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from app.acquisition.models.models import UploadedDocument
from app.pipeline.models import DocumentFormat

DEFAULT_MAX_SIZE_BYTES = 50_000_000  # 50 MB
DEFAULT_ALLOWED_FORMATS: frozenset[DocumentFormat] = frozenset(
    {DocumentFormat.PDF, DocumentFormat.DOCX, DocumentFormat.TXT, DocumentFormat.MARKDOWN}
)


class BaseUploadValidator(ABC):
    """Abstract contract: validate an ``UploadedDocument``, returning human-readable errors."""

    @abstractmethod
    def validate(self, upload: UploadedDocument) -> list[str]:
        """Return validation errors for *upload*; an empty list means valid."""
        ...


class UploadValidator(BaseUploadValidator):
    """Checks file size and format against configurable limits."""

    def __init__(
        self,
        max_size_bytes: int = DEFAULT_MAX_SIZE_BYTES,
        allowed_formats: frozenset[DocumentFormat] = DEFAULT_ALLOWED_FORMATS,
    ) -> None:
        self._max_size_bytes = max_size_bytes
        self._allowed_formats = allowed_formats

    def validate(self, upload: UploadedDocument) -> list[str]:
        errors: list[str] = []

        if upload.size_bytes == 0:
            errors.append("Uploaded file is empty.")
        elif upload.size_bytes > self._max_size_bytes:
            errors.append(
                f"Uploaded file ({upload.size_bytes} bytes) exceeds the maximum allowed size "
                f"({self._max_size_bytes} bytes)."
            )

        suffix = Path(upload.original_filename).suffix.lower().lstrip(".")
        try:
            detected_format = DocumentFormat(suffix)
        except ValueError:
            errors.append(f"Unsupported file extension '.{suffix}'.")
        else:
            if detected_format not in self._allowed_formats:
                errors.append(f"Format '{detected_format.value}' is not permitted for ingestion.")

        return errors
