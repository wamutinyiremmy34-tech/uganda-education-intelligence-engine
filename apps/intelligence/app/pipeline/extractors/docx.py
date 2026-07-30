"""
DOCX extractor — uses ``python-docx`` to extract text and structure.

Design notes
------------
- DOCX files have no native page boundaries; all content is returned as
  a single ``ExtractedPage`` with ``page_number=None``.
- Paragraph styles (Heading 1, Heading 2, …) are preserved as pipe-delimited
  prefix markers so the downstream heading detector can use them:
      ``[H1] Introduction to Fractions``
      ``[H2] What is a fraction?``
  Plain body paragraphs are emitted unchanged.
- Table content is included as a simple grid text representation so no
  information is silently dropped.
- Core document properties (title, author, subject, keywords) are extracted
  from the DOCX metadata when present.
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

# Style name prefixes that indicate heading levels in DOCX
_HEADING_STYLE_MAP: dict[str, str] = {
    "heading 1": "[H1]",
    "heading 2": "[H2]",
    "heading 3": "[H3]",
    "heading 4": "[H4]",
    "title": "[H1]",
    "subtitle": "[H2]",
}


class DOCXExtractor(BaseExtractor):
    """Extract text and heading structure from DOCX files using ``python-docx``."""

    @property
    def supported_format(self) -> DocumentFormat:
        return DocumentFormat.DOCX

    def _extract(self, path: Path) -> ExtractionResult:
        import docx  # deferred import

        warnings: list[str] = []
        lines: list[str] = []

        doc = docx.Document(str(path))

        # ── Core properties ───────────────────────────────────────────────────
        props = doc.core_properties
        title: str = props.title or self._make_title_from_path(path)
        author: str | None = props.author or None

        doc_metadata = {
            k: v
            for k, v in {
                "title": props.title,
                "author": props.author,
                "subject": props.subject,
                "keywords": props.keywords,
                "description": getattr(props, "description", None),
                "created": str(props.created) if props.created else None,
                "modified": str(props.modified) if props.modified else None,
            }.items()
            if v
        }

        # ── Paragraphs ────────────────────────────────────────────────────────
        for para in doc.paragraphs:
            text = para.text.strip()
            if not text:
                continue

            style_name = (para.style.name or "" if para.style else "").lower()
            prefix = _HEADING_STYLE_MAP.get(style_name, "")
            lines.append(f"{prefix} {text}".strip() if prefix else text)

        # ── Tables ────────────────────────────────────────────────────────────
        for table_idx, table in enumerate(doc.tables):
            lines.append(f"[TABLE {table_idx + 1}]")
            for row in table.rows:
                cell_texts = [cell.text.strip() for cell in row.cells]
                lines.append(" | ".join(cell_texts))
            lines.append("[/TABLE]")

        full_text = "\n".join(lines)
        has_content = bool(full_text.strip())

        if not has_content:
            warnings.append("Document contains no extractable text.")

        page = ExtractedPage(
            page_number=None,
            raw_text=full_text,
            char_count=len(full_text),
            has_content=has_content,
            extraction_warnings=warnings.copy(),
        )

        status = ExtractionStatus.SUCCESS if has_content else ExtractionStatus.PARTIAL

        document = RawDocument(
            source_path=str(path),
            format=DocumentFormat.DOCX,
            title=title,
            author=author,
            total_pages=0,       # DOCX has no reliable page count without rendering
            pages=[page],
            document_metadata=doc_metadata,
        )

        return ExtractionResult(
            status=status,
            document=document,
            warnings=warnings,
            source_path=str(path),
        )
