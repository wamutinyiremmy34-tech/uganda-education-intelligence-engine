"""
Curriculum section classifier — maps heading text to ``SectionType``.

Uses a keyword-matching approach tuned to Ugandan NCDC document conventions.
Matching is case-insensitive and checks for substring presence so that
headings like "Learning Outcomes and Objectives" still match correctly.

The classifier is intentionally simple and rule-based — no ML required at
this stage.  It follows the Open/Closed principle: add new keywords to the
``_KEYWORD_MAP`` without touching any other code.
"""

from __future__ import annotations

import re

from app.pipeline.models import SectionType

# ── Keyword map: ordered list of (pattern, SectionType) ───────────────────────
# Earlier entries take priority.

_KEYWORD_MAP: list[tuple[re.Pattern[str], SectionType]] = [
    # Learning outcomes / objectives
    (re.compile(r"learning\s+outcome", re.I), SectionType.LEARNING_OUTCOMES),
    (re.compile(r"by\s+the\s+end\s+of", re.I), SectionType.LEARNING_OUTCOMES),
    (re.compile(r"learner\s+should", re.I), SectionType.LEARNING_OUTCOMES),
    (re.compile(r"\bobjective", re.I), SectionType.OBJECTIVES),
    (re.compile(r"\baim\b", re.I), SectionType.OBJECTIVES),
    (re.compile(r"\bpurpose\b", re.I), SectionType.OBJECTIVES),

    # Topic / sub-topic
    (re.compile(r"^topic\b", re.I), SectionType.TOPIC),
    (re.compile(r"^sub.?topic\b", re.I), SectionType.SUB_TOPIC),
    (re.compile(r"^unit\s+\d", re.I), SectionType.TOPIC),
    (re.compile(r"^chapter\s+\d", re.I), SectionType.TOPIC),
    (re.compile(r"^theme\b", re.I), SectionType.TOPIC),

    # Activities
    (re.compile(r"\bactivit", re.I), SectionType.ACTIVITIES),
    (re.compile(r"\btask\b", re.I), SectionType.ACTIVITIES),
    (re.compile(r"\bpractice\b", re.I), SectionType.ACTIVITIES),
    (re.compile(r"\bexercise", re.I), SectionType.EXERCISES),
    (re.compile(r"\bdrills?\b", re.I), SectionType.EXERCISES),
    (re.compile(r"\bworksheet", re.I), SectionType.EXERCISES),

    # Examples
    (re.compile(r"\bexample", re.I), SectionType.EXAMPLES),
    (re.compile(r"\billustration", re.I), SectionType.EXAMPLES),
    (re.compile(r"\bworked\s+problem", re.I), SectionType.EXAMPLES),

    # Assessment
    (re.compile(r"\bassessment\b", re.I), SectionType.ASSESSMENT),
    (re.compile(r"\bevaluation\b", re.I), SectionType.ASSESSMENT),
    (re.compile(r"\btest\b", re.I), SectionType.ASSESSMENT),
    (re.compile(r"\bquiz\b", re.I), SectionType.ASSESSMENT),
    (re.compile(r"\bexam\b", re.I), SectionType.ASSESSMENT),
    (re.compile(r"\bself.?check", re.I), SectionType.ASSESSMENT),
    (re.compile(r"\breviewing\b", re.I), SectionType.ASSESSMENT),

    # Summary / conclusion
    (re.compile(r"\bsummary\b", re.I), SectionType.SUMMARY),
    (re.compile(r"\bconclusion\b", re.I), SectionType.SUMMARY),
    (re.compile(r"\bkey\s+point", re.I), SectionType.SUMMARY),
    (re.compile(r"\bwhat\s+(you\s+)?learned\b", re.I), SectionType.SUMMARY),
    (re.compile(r"\brecap\b", re.I), SectionType.SUMMARY),

    # References
    (re.compile(r"\breference", re.I), SectionType.REFERENCES),
    (re.compile(r"\bbibliograph", re.I), SectionType.REFERENCES),
    (re.compile(r"\bfurther\s+reading", re.I), SectionType.REFERENCES),
    (re.compile(r"\bresource", re.I), SectionType.REFERENCES),

    # Introduction
    (re.compile(r"\bintroduction\b", re.I), SectionType.INTRODUCTION),
    (re.compile(r"\bbackground\b", re.I), SectionType.INTRODUCTION),
    (re.compile(r"\boverview\b", re.I), SectionType.INTRODUCTION),
    (re.compile(r"\bpreface\b", re.I), SectionType.INTRODUCTION),

    # Content (generic fallback before UNKNOWN)
    (re.compile(r"\bcontent\b", re.I), SectionType.CONTENT),
    (re.compile(r"\bnotes?\b", re.I), SectionType.CONTENT),
    (re.compile(r"\bexplanation\b", re.I), SectionType.CONTENT),
    (re.compile(r"\bdefinition", re.I), SectionType.CONTENT),
]


class CurriculumSectionClassifier:
    """
    Map a heading string to a ``SectionType``.

    Usage::

        classifier = CurriculumSectionClassifier()
        section_type = classifier.classify("Learning Outcomes")
        # SectionType.LEARNING_OUTCOMES
    """

    def classify(self, heading_text: str) -> SectionType:
        """
        Return the best-matching ``SectionType`` for *heading_text*.

        Falls back to ``SectionType.UNKNOWN`` when no keyword matches.
        """
        for pattern, section_type in _KEYWORD_MAP:
            if pattern.search(heading_text):
                return section_type
        return SectionType.UNKNOWN

    def classify_many(self, headings: list[str]) -> list[SectionType]:
        """Classify a list of heading strings in one call."""
        return [self.classify(h) for h in headings]


# ══════════════════════════════════════════════════════════════════════════════
# CurriculumMetadataDetector
# ══════════════════════════════════════════════════════════════════════════════

from dataclasses import dataclass

from app.pipeline.models import (
    ClassLevel,
    DocumentType,
    EducationLevelHint,
    SubjectHint,
)


@dataclass(frozen=True)
class CurriculumMetadata:
    """
    Document-level curriculum attributes inferred from text content.

    All fields default to their UNKNOWN variants so consumers can always
    check ``field != *.UNKNOWN`` rather than guard against ``None``.
    """

    education_level: EducationLevelHint = EducationLevelHint.UNKNOWN
    class_level: ClassLevel = ClassLevel.UNKNOWN
    subject: SubjectHint = SubjectHint.UNKNOWN
    document_type: DocumentType = DocumentType.UNKNOWN
    detected_title: str = ""
    confidence_notes: list[str] = ()  # type: ignore[assignment]

    def __post_init__(self) -> None:
        # Ensure mutable default is converted to tuple for frozen dataclass
        if not isinstance(self.confidence_notes, tuple):
            object.__setattr__(self, "confidence_notes", tuple(self.confidence_notes))


# ── Class / grade patterns ─────────────────────────────────────────────────────

_CLASS_PATTERNS: list[tuple[re.Pattern[str], ClassLevel]] = [
    (re.compile(r"\bp[- ]?1\b", re.I), ClassLevel.P1),
    (re.compile(r"\bp[- ]?2\b", re.I), ClassLevel.P2),
    (re.compile(r"\bp[- ]?3\b", re.I), ClassLevel.P3),
    (re.compile(r"\bp[- ]?4\b", re.I), ClassLevel.P4),
    (re.compile(r"\bp[- ]?5\b", re.I), ClassLevel.P5),
    (re.compile(r"\bp[- ]?6\b", re.I), ClassLevel.P6),
    (re.compile(r"\bp[- ]?7\b", re.I), ClassLevel.P7),
    (re.compile(r"\bs[- ]?1\b", re.I), ClassLevel.S1),
    (re.compile(r"\bs[- ]?2\b", re.I), ClassLevel.S2),
    (re.compile(r"\bs[- ]?3\b", re.I), ClassLevel.S3),
    (re.compile(r"\bs[- ]?4\b", re.I), ClassLevel.S4),
    (re.compile(r"\bs[- ]?5\b", re.I), ClassLevel.S5),
    (re.compile(r"\bs[- ]?6\b", re.I), ClassLevel.S6),
    # Verbose forms
    (re.compile(r"primary\s+one\b", re.I), ClassLevel.P1),
    (re.compile(r"primary\s+two\b", re.I), ClassLevel.P2),
    (re.compile(r"primary\s+three\b", re.I), ClassLevel.P3),
    (re.compile(r"primary\s+four\b", re.I), ClassLevel.P4),
    (re.compile(r"primary\s+five\b", re.I), ClassLevel.P5),
    (re.compile(r"primary\s+six\b", re.I), ClassLevel.P6),
    (re.compile(r"primary\s+seven\b", re.I), ClassLevel.P7),
    (re.compile(r"senior\s+one\b", re.I), ClassLevel.S1),
    (re.compile(r"senior\s+two\b", re.I), ClassLevel.S2),
    (re.compile(r"senior\s+three\b", re.I), ClassLevel.S3),
    (re.compile(r"senior\s+four\b", re.I), ClassLevel.S4),
    (re.compile(r"senior\s+five\b", re.I), ClassLevel.S5),
    (re.compile(r"senior\s+six\b", re.I), ClassLevel.S6),
]

# ── Education level patterns ───────────────────────────────────────────────────

_LEVEL_PATTERNS: list[tuple[re.Pattern[str], EducationLevelHint]] = [
    (re.compile(r"\bnursery\b", re.I), EducationLevelHint.NURSERY),
    (re.compile(r"\bprimary\b", re.I), EducationLevelHint.PRIMARY),
    # More specific patterns must come before the generic "secondary"
    (re.compile(r"\bupper\s+secondary\b", re.I), EducationLevelHint.UPPER_SECONDARY),
    (re.compile(r"\ba[.-]level\b", re.I), EducationLevelHint.UPPER_SECONDARY),
    (re.compile(r"\bo[.-]level\b", re.I), EducationLevelHint.LOWER_SECONDARY),
    (re.compile(r"\blower\s+secondary\b", re.I), EducationLevelHint.LOWER_SECONDARY),
    (re.compile(r"\bsecondary\b", re.I), EducationLevelHint.LOWER_SECONDARY),
    (re.compile(r"\buniversity\b|\btertiary\b|\bcollege\b", re.I), EducationLevelHint.TERTIARY),
    (re.compile(r"\bvocational\b|\btvet\b", re.I), EducationLevelHint.VOCATIONAL),
]

# ── Subject patterns ───────────────────────────────────────────────────────────

_SUBJECT_PATTERNS: list[tuple[re.Pattern[str], SubjectHint]] = [
    (re.compile(r"\bmathematics\b|\bmaths?\b", re.I), SubjectHint.MATHEMATICS),
    (re.compile(r"\benglish\b", re.I), SubjectHint.ENGLISH),
    (re.compile(r"\b(integrated\s+)?science\b", re.I), SubjectHint.SCIENCE),
    (re.compile(r"\bsocial\s+studies\b|\bsst\b", re.I), SubjectHint.SOCIAL_STUDIES),
    (re.compile(r"\b(information\s+(and\s+)?communication\s+technology|ict|computer)", re.I),
     SubjectHint.ICT),
    (re.compile(r"\bkiswahili\b|\bswahili\b", re.I), SubjectHint.KISWAHILI),
    (re.compile(r"\b(christian|islamic|religious)\s+(religious\s+)?education\b|\bcre\b|\bire\b",
                re.I), SubjectHint.RELIGIOUS_EDUCATION),
    (re.compile(r"\bphysical\s+education\b|\bpe\b", re.I), SubjectHint.PHYSICAL_EDUCATION),
    (re.compile(r"\bagriculture\b", re.I), SubjectHint.AGRICULTURE),
    (re.compile(r"\bhistory\b", re.I), SubjectHint.HISTORY),
    (re.compile(r"\bgeography\b", re.I), SubjectHint.GEOGRAPHY),
    (re.compile(r"\bbiology\b", re.I), SubjectHint.BIOLOGY),
    (re.compile(r"\bchemistry\b", re.I), SubjectHint.CHEMISTRY),
    (re.compile(r"\bphysics\b", re.I), SubjectHint.PHYSICS),
    (re.compile(r"\bcommerce\b", re.I), SubjectHint.COMMERCE),
    (re.compile(r"\bhome\s+economics\b", re.I), SubjectHint.HOME_ECONOMICS),
    (re.compile(r"\barts?\s+(and\s+)?crafts?\b", re.I), SubjectHint.ARTS_AND_CRAFTS),
    (re.compile(r"\bmusic\b", re.I), SubjectHint.MUSIC),
]

# ── Document type patterns ─────────────────────────────────────────────────────

_DOCTYPE_PATTERNS: list[tuple[re.Pattern[str], DocumentType]] = [
    (re.compile(r"\bscheme\s+of\s+work\b", re.I), DocumentType.SCHEME_OF_WORK),
    (re.compile(r"\blesson\s+plan\b", re.I), DocumentType.LESSON_PLAN),
    (re.compile(r"\bmarking\s+(scheme|guide)\b", re.I), DocumentType.MARKING_SCHEME),
    (re.compile(r"\bpast\s+paper\b|\bprevious\s+paper\b", re.I), DocumentType.PAST_PAPER),
    (re.compile(r"\bexamination\b|\bexam\s+paper\b|\buneb\b", re.I), DocumentType.PAST_PAPER),
    (re.compile(r"\bstudy\s+guide\b|\brevision\s+guide\b", re.I), DocumentType.STUDY_GUIDE),
    (re.compile(r"\btextbook\b|\bpupil[\'\s]s?\s+book\b|\blearner[\'\s]s?\s+book\b", re.I),
     DocumentType.TEXTBOOK),
    (re.compile(r"\bsyllabus\b|\bcurriculum\b", re.I), DocumentType.SYLLABUS),
    (re.compile(r"\bworksheet\b|\bresource\s+sheet\b|\bhandout\b", re.I),
     DocumentType.RESOURCE_SHEET),
]


class CurriculumMetadataDetector:
    """
    Infer document-level curriculum metadata from plain text.

    Works on the first ``scan_lines`` lines of the cleaned document text
    (plus the document title), so it is fast even for large files.

    Usage::

        detector = CurriculumMetadataDetector()
        meta = detector.detect(cleaned_text, document_title="Mathematics P5")
    """

    def __init__(self, scan_lines: int = 60) -> None:
        """
        Args:
            scan_lines: Number of lines from the start of the document to
                        scan for metadata signals.  60 lines covers most
                        title pages and preambles.
        """
        self._scan_lines = scan_lines

    def detect(
        self,
        text: str,
        document_title: str = "",
    ) -> CurriculumMetadata:
        """
        Analyse *text* and return inferred curriculum metadata.

        The method scans the first ``scan_lines`` lines plus the
        ``document_title`` string for signals, collecting all matches
        before picking the highest-confidence result for each field.

        Args:
            text:           Cleaned document text.
            document_title: Title string from extraction metadata (can be empty).

        Returns:
            ``CurriculumMetadata`` with all available fields populated;
            unknown fields carry their ``*.UNKNOWN`` default.
        """
        # Scan window: title + first N lines
        lines = text.split("\n")[: self._scan_lines]
        scan_text = document_title + "\n" + "\n".join(lines)

        notes: list[str] = []

        class_level = self._detect_class(scan_text, notes)
        education_level = self._detect_education_level(scan_text, class_level, notes)
        subject = self._detect_subject(scan_text, notes)
        document_type = self._detect_document_type(scan_text, notes)
        detected_title = self._detect_title(text, document_title)

        return CurriculumMetadata(
            education_level=education_level,
            class_level=class_level,
            subject=subject,
            document_type=document_type,
            detected_title=detected_title,
            confidence_notes=notes,  # type: ignore[arg-type]
        )

    # ── Private helpers ────────────────────────────────────────────────────────

    def _detect_class(self, text: str, notes: list[str]) -> ClassLevel:
        for pattern, level in _CLASS_PATTERNS:
            if pattern.search(text):
                notes.append(f"class_level: matched '{level}' via pattern '{pattern.pattern}'")
                return level
        return ClassLevel.UNKNOWN

    def _detect_education_level(
        self,
        text: str,
        class_level: ClassLevel,
        notes: list[str],
    ) -> EducationLevelHint:
        # Derive from class level first (most reliable signal)
        if class_level != ClassLevel.UNKNOWN:
            if class_level.value.startswith("p"):
                notes.append("education_level: derived PRIMARY from class level")
                return EducationLevelHint.PRIMARY
            if class_level.value in ("s1", "s2", "s3", "s4"):
                notes.append("education_level: derived LOWER_SECONDARY from class level")
                return EducationLevelHint.LOWER_SECONDARY
            if class_level.value in ("s5", "s6"):
                notes.append("education_level: derived UPPER_SECONDARY from class level")
                return EducationLevelHint.UPPER_SECONDARY

        # Fall back to text patterns
        for pattern, level in _LEVEL_PATTERNS:
            if pattern.search(text):
                notes.append(
                    f"education_level: matched '{level}' via pattern '{pattern.pattern}'"
                )
                return level
        return EducationLevelHint.UNKNOWN

    def _detect_subject(self, text: str, notes: list[str]) -> SubjectHint:
        for pattern, subject in _SUBJECT_PATTERNS:
            if pattern.search(text):
                notes.append(f"subject: matched '{subject}' via pattern '{pattern.pattern}'")
                return subject
        return SubjectHint.UNKNOWN

    def _detect_document_type(self, text: str, notes: list[str]) -> DocumentType:
        for pattern, doc_type in _DOCTYPE_PATTERNS:
            if pattern.search(text):
                notes.append(
                    f"document_type: matched '{doc_type}' via pattern '{pattern.pattern}'"
                )
                return doc_type
        return DocumentType.UNKNOWN

    @staticmethod
    def _detect_title(text: str, metadata_title: str) -> str:
        """
        Choose the best available title.

        Priority:
        1. Non-empty metadata title (from PDF/DOCX properties)
        2. First non-blank line of the cleaned text
        3. Empty string if nothing is available
        """
        if metadata_title and metadata_title.strip():
            return metadata_title.strip()

        for line in text.split("\n"):
            stripped = line.strip()
            # Skip heading markers left by the DOCX extractor
            if stripped and not stripped.startswith("["):
                return stripped

        return ""
