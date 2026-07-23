"""
Markdown extractor — handles .md files.

Markdown is plain text, so extraction reuses ``TextExtractor`` entirely
(encoding detection, size guard, single-page model) — only the declared
``supported_format`` differs. The Markdown structure itself (``#``
headings, etc.) is not parsed here; ``HeadingDetector`` already recognises
ATX-style ``#`` headings during the pipeline's detection stage, so no
second parser is needed.
"""

from __future__ import annotations

from app.pipeline.extractors.text import TextExtractor
from app.pipeline.models import DocumentFormat


class MarkdownExtractor(TextExtractor):
    """Extract plain text from .md files — identical to ``TextExtractor`` but tagged as Markdown."""

    @property
    def supported_format(self) -> DocumentFormat:
        return DocumentFormat.MARKDOWN
