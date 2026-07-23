"""
Plain-text extractor — handles .txt and any UTF-8 / latin-1 encoded text file.

Design notes
------------
- ``chardet`` is used to detect encoding when the file is not valid UTF-8.
- The entire file is returned as a single ``ExtractedPage`` with
  ``page_number=None`` (plain text has no page concept).
- Files larger than ``MAX_FILE_SIZE_MB`` emit a warning but are still
  processed — we do not truncate curriculum documents silently.
"""

from __future__ import annotations

from pathlib import Path

from app.pipeline.extractors.base import BaseExtractor
from app.pipeline.models import (
    DocumentFormat,
    ExtractedPage,
    ExtractionResult,
    ExtractionStatus,
    RawDocument,
)

MAX_FILE_SIZE_MB: float = 50.0


class TextExtractor(BaseExtractor):
    """Extract plain text from .txt files, detecting encoding automatically."""

    @property
    def supported_format(self) -> DocumentFormat:
        return DocumentFormat.TXT

    def _extract(self, path: Path) -> ExtractionResult:
        import chardet  # deferred import

        warnings: list[str] = []
        detected_encoding: str = "utf-8"

        # ── Size guard ────────────────────────────────────────────────────────
        size_mb = path.stat().st_size / (1024 * 1024)
        if size_mb > MAX_FILE_SIZE_MB:
            warnings.append(
                f"File is {size_mb:.1f} MB — larger than the recommended "
                f"{MAX_FILE_SIZE_MB} MB limit. Processing anyway."
            )

        # ── Encoding detection ────────────────────────────────────────────────
        raw_bytes = path.read_bytes()

        try:
            text = raw_bytes.decode("utf-8")
            detected_encoding = "utf-8"
        except UnicodeDecodeError:
            detection = chardet.detect(raw_bytes)
            detected_encoding = detection.get("encoding") or "latin-1"
            confidence = detection.get("confidence", 0.0)

            warnings.append(
                f"File is not valid UTF-8. "
                f"Detected encoding: {detected_encoding} "
                f"(confidence {confidence:.0%})."
            )
            try:
                text = raw_bytes.decode(detected_encoding, errors="replace")
            except (LookupError, UnicodeDecodeError):
                text = raw_bytes.decode("latin-1", errors="replace")
                detected_encoding = "latin-1"
                warnings.append(
                    f"Fallback to latin-1 after decoding failure with {detected_encoding}."
                )

        has_content = bool(text.strip())
        if not has_content:
            warnings.append("File appears to be empty or contains only whitespace.")

        title = self._make_title_from_path(path)

        page = ExtractedPage(
            page_number=None,
            raw_text=text,
            char_count=len(text),
            has_content=has_content,
            extraction_warnings=warnings.copy(),
        )

        status = ExtractionStatus.SUCCESS if has_content else ExtractionStatus.PARTIAL

        document = RawDocument(
            source_path=str(path),
            format=self.supported_format,
            title=title,
            total_pages=0,
            pages=[page],
            encoding=detected_encoding,
        )

        return ExtractionResult(
            status=status,
            document=document,
            warnings=warnings,
            source_path=str(path),
        )
