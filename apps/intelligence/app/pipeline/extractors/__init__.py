"""
pipeline.extractors — public re-exports.

Usage::

    from app.pipeline.extractors import PDFExtractor, DOCXExtractor, TextExtractor, MarkdownExtractor
    from app.pipeline.extractors import get_extractor
"""

from app.pipeline.extractors.base import BaseExtractor
from app.pipeline.extractors.docx import DOCXExtractor
from app.pipeline.extractors.markdown import MarkdownExtractor
from app.pipeline.extractors.pdf import PDFExtractor
from app.pipeline.extractors.text import TextExtractor
from app.pipeline.models import DocumentFormat


def get_extractor(format: DocumentFormat) -> BaseExtractor:
    """
    Return the appropriate extractor for *format*.

    Raises:
        ValueError: If no extractor is registered for the given format.
    """
    registry: dict[DocumentFormat, BaseExtractor] = {
        DocumentFormat.PDF: PDFExtractor(),
        DocumentFormat.DOCX: DOCXExtractor(),
        DocumentFormat.TXT: TextExtractor(),
        DocumentFormat.MARKDOWN: MarkdownExtractor(),
    }
    extractor = registry.get(format)
    if extractor is None:
        raise ValueError(
            f"No extractor registered for format '{format}'. "
            f"Supported formats: {list(registry.keys())}"
        )
    return extractor


def extractor_for_path(path: "str | __import__('pathlib').Path") -> BaseExtractor:
    """
    Infer the correct extractor from a file's extension.

    Raises:
        ValueError: If the extension is not recognised.
    """
    from pathlib import Path

    suffix = Path(path).suffix.lower().lstrip(".")
    try:
        fmt = DocumentFormat(suffix)
    except ValueError:
        raise ValueError(
            f"Cannot infer extractor for extension '.{suffix}'. "
            f"Supported: {[f.value for f in DocumentFormat if f != DocumentFormat.UNKNOWN]}"
        )
    return get_extractor(fmt)


__all__ = [
    "BaseExtractor",
    "PDFExtractor",
    "DOCXExtractor",
    "TextExtractor",
    "MarkdownExtractor",
    "get_extractor",
    "extractor_for_path",
]
