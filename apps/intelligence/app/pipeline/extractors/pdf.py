"""
PDF extractor — uses ``pypdf`` to extract text page-by-page.

Design notes
------------
- One ``ExtractedPage`` per PDF page; page numbers are 1-based.
- Pages whose extracted text is empty or whitespace-only are flagged
  ``has_content=False`` (common for scanned/image-only PDFs).
- PDF metadata (title, author, creation date) is harvested from the
  document info dictionary when present.
- Extraction errors on individual pages are recorded as warnings so the
  rest of the document is still usable.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.pipeline.extractors.base import BaseExtractor
from app.pipeline.models import (
    DocumentFormat,
    ExtractedPage,
    ExtractionResult,
    ExtractionStatus,
    RawDocument,
)


class PDFExtractor(BaseExtractor):
    """Extract text from PDF files using ``pypdf``."""

    @property
    def supported_format(self) -> DocumentFormat:
        return DocumentFormat.PDF

    def _extract(self, path: Path) -> ExtractionResult:
        import pypdf  # deferred import — only required when processing PDFs

        warnings: list[str] = []
        pages: list[ExtractedPage] = []
        doc_metadata: dict[str, Any] = {}
        title: str | None = None
        author: str | None = None

        reader = pypdf.PdfReader(str(path))

        # ── Metadata ──────────────────────────────────────────────────────────
        if reader.metadata:
            raw_meta = dict(reader.metadata)
            doc_metadata = {
                str(k).lstrip("/"): str(v) for k, v in raw_meta.items() if v
            }
            title = doc_metadata.get("Title") or self._make_title_from_path(path)
            author = doc_metadata.get("Author")

        if not title:
            title = self._make_title_from_path(path)

        total_pages = len(reader.pages)

        # ── Per-page extraction ────────────────────────────────────────────────
        for page_idx, page in enumerate(reader.pages):
            page_number = page_idx + 1
            page_warnings: list[str] = []

            try:
                raw_text = page.extract_text() or ""
            except Exception as exc:  # noqa: BLE001
                raw_text = ""
                page_warnings.append(
                    f"Page {page_number}: extraction error — {type(exc).__name__}: {exc}"
                )
                warnings.extend(page_warnings)

            has_content = bool(raw_text.strip())
            if not has_content:
                page_warnings.append(f"Page {page_number}: no extractable text (may be image-only).")
                warnings.extend(page_warnings)

            pages.append(
                ExtractedPage(
                    page_number=page_number,
                    raw_text=raw_text,
                    char_count=len(raw_text),
                    has_content=has_content,
                    extraction_warnings=page_warnings,
                )
            )

        # ── Determine status ───────────────────────────────────────────────────
        content_count = sum(1 for p in pages if p.has_content)
        if content_count == 0:
            status = ExtractionStatus.PARTIAL
            warnings.append(
                "No pages contained extractable text. "
                "The PDF may be image-only and require OCR."
            )
        elif content_count < total_pages:
            status = ExtractionStatus.PARTIAL
        else:
            status = ExtractionStatus.SUCCESS

        document = RawDocument(
            source_path=str(path),
            format=DocumentFormat.PDF,
            title=title,
            author=author,
            total_pages=total_pages,
            pages=pages,
            document_metadata=doc_metadata,
        )

        return ExtractionResult(
            status=status,
            document=document,
            warnings=warnings,
            source_path=str(path),
        )
