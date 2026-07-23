"""Pre-extraction document classification."""

from __future__ import annotations

from app.acquisition.classification.classifier import (
    BaseDocumentClassifier,
    DocumentClassification,
    FilenameDocumentClassifier,
)

__all__ = ["BaseDocumentClassifier", "DocumentClassification", "FilenameDocumentClassifier"]
