"""
pipeline — Curriculum Intelligence Pipeline.

Top-level convenience imports::

    from app.pipeline import PipelineService, PipelineResult
    from app.pipeline import TextCleaner, HeadingDetector, SectionDetector
    from app.pipeline import CurriculumMetadataDetector, CurriculumMetadata
"""

from app.pipeline.cleaners.text_cleaner import TextCleaner
from app.pipeline.detectors.curriculum import (
    CurriculumMetadata,
    CurriculumMetadataDetector,
    CurriculumSectionClassifier,
)
from app.pipeline.detectors.headings import DetectedHeading, HeadingDetector
from app.pipeline.detectors.sections import DetectedSection, SectionDetector
from app.pipeline.extractors import (
    DOCXExtractor,
    PDFExtractor,
    TextExtractor,
    extractor_for_path,
    get_extractor,
)
from app.pipeline.models import (
    ClassLevel,
    DocumentFormat,
    DocumentType,
    EducationLevelHint,
    ExtractedPage,
    ExtractionResult,
    ExtractionStatus,
    HeadingLevel,
    RawDocument,
    SectionType,
    SubjectHint,
)
from app.pipeline.services.pipeline_service import PipelineResult, PipelineService
from app.pipeline.transformers.intermediate import (
    IntermediateDocument,
    IntermediateDocumentBuilder,
)

__all__ = [
    # Service
    "PipelineService",
    "PipelineResult",
    # Extractors
    "PDFExtractor",
    "DOCXExtractor",
    "TextExtractor",
    "get_extractor",
    "extractor_for_path",
    # Cleaners
    "TextCleaner",
    # Detectors
    "HeadingDetector",
    "DetectedHeading",
    "SectionDetector",
    "DetectedSection",
    "CurriculumSectionClassifier",
    "CurriculumMetadataDetector",
    "CurriculumMetadata",
    # Transformers
    "IntermediateDocument",
    "IntermediateDocumentBuilder",
    # Models — original
    "DocumentFormat",
    "SectionType",
    "HeadingLevel",
    "ExtractionStatus",
    "ExtractionResult",
    "ExtractedPage",
    "RawDocument",
    # Models — v2 curriculum enums
    "EducationLevelHint",
    "SubjectHint",
    "ClassLevel",
    "DocumentType",
]
