"""
Deterministic field mapping — ``IntermediateDocument`` sections → CKO schema fields.

Every function and method in this module is a pure, rule-based transformation.
There is no LLM inference, no embedding, and no network access anywhere in this
file. Content that is not explicitly present in the source document is never
fabricated; where the CKO schema mandates a field the pipeline cannot observe
(see the module docstring notes below on ``Curriculum`` and ``Competency``),
the gap is filled with a clearly-documented, mechanically-derived value rather
than an invented fact.

Two deliberate, disclosed exceptions to "only use content present in the
source document"
---------------------------------------------------------------------------
1. ``Curriculum`` (code / name / authority / year) — the pipeline does not
   (and structurally cannot, without an official NCDC registry lookup) detect
   *which* named curriculum framework a document belongs to. ``_CURRICULUM_REGISTRY``
   supplies the standard Ugandan NCDC curriculum descriptor for each
   ``EducationLevelHint``. This is fixed platform reference data — the same
   for every document at a given education level — not a per-document
   invented fact.
2. ``Competency`` — the CKO schema requires at least one ``Competency`` per
   object, but no ``SectionType`` in the pipeline corresponds to a
   "competencies" section. ``derive_competencies`` mechanically restates the
   topic's own learning outcomes (extracted verbatim from the document) as a
   single competency statement using a fixed template. No new factual claim
   is introduced — the words describing *what* the learner does still come
   from the topic name and, indirectly, its outcomes.

Everything else (Subject, Education Level, Class, Topic, Learning Outcomes,
Examples, Activities, Assessment, Metadata) is derived strictly from fields
already present on the ``IntermediateDocument``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from pydantic import ValidationError

from app.knowledge.schemas.content import AssessmentItem, KnowledgeContent
from app.knowledge.schemas.curriculum import (
    Competency,
    Curriculum,
    EducationLevelInfo,
    LearningOutcome,
    Subject,
    Topic,
)
from app.knowledge.schemas.enums import (
    AssessmentItemType,
    CompetencyType,
    ContentType,
    DifficultyLevel,
    EducationLevel,
    SubjectArea,
)
from app.knowledge.schemas.metadata import CKOMetadata
from app.pipeline.models import ClassLevel, DocumentType, EducationLevelHint, SectionType
from app.pipeline.transformers.intermediate import IntermediateDocument, IntermediateSection

# ══════════════════════════════════════════════════════════════════════════════
# Topic block splitting
# ══════════════════════════════════════════════════════════════════════════════

_TOPIC_BOUNDARY_TYPES = (SectionType.TOPIC, SectionType.SUB_TOPIC)

# Strips a structural label ("Topic:", "Sub-topic:", "Unit 3:", "Chapter 2 —")
# from a heading before it is used as a Topic's display name. This is pure
# formatting cleanup — it removes a document-structure marker, not content.
_TOPIC_LABEL_PREFIX = re.compile(
    r"^(?:sub[\s-]?topic|topic|unit\s*\d*|chapter\s*\d*)\s*[:.\-—]?\s*", re.I
)


def _clean_topic_title(raw_heading: str) -> str:
    stripped = _TOPIC_LABEL_PREFIX.sub("", raw_heading.strip()).strip()
    return stripped or raw_heading.strip()


@dataclass(frozen=True)
class TopicBlock:
    """
    One topic's worth of sections, grouped from a single ``IntermediateDocument``.

    A document with N distinct TOPIC/SUB_TOPIC headings yields N ``TopicBlock``
    instances, each destined to become exactly one CKO. A document with no
    topic heading at all yields a single implicit block covering everything.
    """

    index: int
    title: str
    heading_section: IntermediateSection | None
    member_sections: list[IntermediateSection] = field(default_factory=list)

    @property
    def all_sections(self) -> list[IntermediateSection]:
        """All sections belonging to this block, heading section first."""
        if self.heading_section is None:
            return list(self.member_sections)
        return [self.heading_section, *self.member_sections]


def split_into_topic_blocks(document: IntermediateDocument) -> list[TopicBlock]:
    """
    Group a document's sections into one ``TopicBlock`` per detected topic.

    Sections appearing before the first TOPIC/SUB_TOPIC heading (e.g. a
    document-level introduction or learning-outcomes preamble) are attached to
    the first block rather than discarded. Documents with no TOPIC/SUB_TOPIC
    heading at all are treated as a single implicit topic covering the whole
    document.
    """
    sections = document.sections
    boundaries = [
        i for i, section in enumerate(sections) if section.section_type in _TOPIC_BOUNDARY_TYPES
    ]

    fallback_title = (
        document.detected_title.strip() or document.title.strip() or "Untitled Topic"
    )

    if not boundaries:
        return [
            TopicBlock(
                index=0,
                title=fallback_title,
                heading_section=None,
                member_sections=list(sections),
            )
        ]

    leading_sections = sections[: boundaries[0]]
    blocks: list[TopicBlock] = []

    for block_index, start in enumerate(boundaries):
        end = boundaries[block_index + 1] if block_index + 1 < len(boundaries) else len(sections)
        heading_section = sections[start]
        member_sections = list(sections[start + 1 : end])
        if block_index == 0 and leading_sections:
            member_sections = list(leading_sections) + member_sections

        raw_heading = (heading_section.heading or "").strip()
        title = (_clean_topic_title(raw_heading) if raw_heading else "") or fallback_title or f"Topic {block_index + 1}"
        blocks.append(
            TopicBlock(
                index=block_index,
                title=title,
                heading_section=heading_section,
                member_sections=member_sections,
            )
        )

    return blocks


# ══════════════════════════════════════════════════════════════════════════════
# Bloom's-level inference (learning outcome verbs)
# ══════════════════════════════════════════════════════════════════════════════

_BLOOM_VERB_PATTERNS: list[tuple[re.Pattern[str], DifficultyLevel]] = [
    (
        re.compile(r"\b(create|design|compose|construct|formulate|generate|produce|plan|devise)\b", re.I),
        DifficultyLevel.CREATE,
    ),
    (
        re.compile(r"\b(evaluate|judge|critique|justify|assess|argue|defend|recommend)\b", re.I),
        DifficultyLevel.EVALUATE,
    ),
    (
        re.compile(
            r"\b(analyse|analyze|compare|contrast|differentiate|examine|categorise|categorize|distinguish)\b",
            re.I,
        ),
        DifficultyLevel.ANALYSE,
    ),
    (
        re.compile(r"\b(apply|solve|use|demonstrate|calculate|implement|illustrate|compute|perform)\b", re.I),
        DifficultyLevel.APPLY,
    ),
    (
        re.compile(r"\b(explain|describe|summarise|summarize|discuss|interpret|classify)\b", re.I),
        DifficultyLevel.UNDERSTAND,
    ),
    (
        re.compile(r"\b(list|define|identify|name|recall|state|label)\b", re.I),
        DifficultyLevel.REMEMBER,
    ),
]

_BLOOM_ORDER: list[DifficultyLevel] = [
    DifficultyLevel.REMEMBER,
    DifficultyLevel.UNDERSTAND,
    DifficultyLevel.APPLY,
    DifficultyLevel.ANALYSE,
    DifficultyLevel.EVALUATE,
    DifficultyLevel.CREATE,
]


def infer_bloom_level(statement: str) -> DifficultyLevel:
    """
    Infer a Bloom's-taxonomy level from the action verb in *statement*.

    Patterns are checked from most- to least-cognitively-demanding; the first
    (highest) match wins. Falls back to ``UNDERSTAND`` when no known verb is
    present — a neutral default, not a claim about the source content.
    """
    for pattern, level in _BLOOM_VERB_PATTERNS:
        if pattern.search(statement):
            return level
    return DifficultyLevel.UNDERSTAND


def _highest_bloom_level(levels: list[DifficultyLevel]) -> DifficultyLevel:
    if not levels:
        return DifficultyLevel.UNDERSTAND
    return max(levels, key=_BLOOM_ORDER.index)


# ══════════════════════════════════════════════════════════════════════════════
# Learning outcome line extraction
# ══════════════════════════════════════════════════════════════════════════════

_BULLET_PREFIX = re.compile(r"^\s*(?:[-*•]|\d+[\.\)])\s*")
_OUTCOME_PREAMBLE = re.compile(
    r"^(by the end|learners?\s+(will|should)|the learner should)\b.*:\s*$", re.I
)
_MIN_OUTCOME_LENGTH = 10  # mirrors LearningOutcome.statement min_length


def split_outcome_lines(body: str) -> list[str]:
    """
    Split a LEARNING_OUTCOMES section body into individual outcome statements.

    Handles bulleted/numbered lists and skips generic preamble sentences
    ("By the end of this topic, the learner should be able to:") that
    introduce the list without being an outcome themselves.
    """
    outcomes: list[str] = []
    for raw_line in body.split("\n"):
        line = raw_line.strip()
        if not line or _OUTCOME_PREAMBLE.match(line):
            continue
        candidate = _BULLET_PREFIX.sub("", line).strip()
        if len(candidate) >= _MIN_OUTCOME_LENGTH:
            outcomes.append(candidate)
    return outcomes


# ══════════════════════════════════════════════════════════════════════════════
# Assessment item extraction (deterministic Q/A grammar)
# ══════════════════════════════════════════════════════════════════════════════
#
# Recognised grammar, one question per block:
#
#   Q1. <question text>
#   A) <option>
#   B) <option>
#   Answer: <letter or option text>
#   Explanation: <rationale text>
#
# or, without options:
#
#   Q: <question text>
#   Answer: <True|False|short text>
#   Explanation: <rationale text>
#
# A block that is missing both a resolvable "Answer" line and an
# "Explanation" line is skipped (with a warning) rather than invented —
# ``AssessmentItem.correct_answer`` and ``.explanation`` are both mandatory,
# non-empty fields, and there is no basis for guessing their content.

_QUESTION_BLOCK_SPLIT = re.compile(r"(?=^\s*Q(?:uestion)?\s*\d*\s*[:.)]\s*)", re.I | re.M)
_QUESTION_PREFIX = re.compile(r"^\s*Q(?:uestion)?\s*\d*\s*[:.)]\s*", re.I)
_OPTION_LINE = re.compile(r"^\s*([A-D])[\.\)]\s+(.+)$", re.M)
_ANSWER_LINE = re.compile(r"^\s*(?:correct\s+answer|answer)\s*[:\-]\s*(.+)$", re.I | re.M)
_EXPLANATION_LINE = re.compile(r"^\s*(?:explanation|reason)\s*[:\-]\s*(.+)$", re.I | re.M)

_MAX_SHORT_ANSWER_WORDS = 25


def extract_assessment_items(
    body: str,
    difficulty: DifficultyLevel,
    start_index: int = 1,
) -> tuple[list[AssessmentItem], list[str]]:
    """
    Parse an ASSESSMENT section body into ``AssessmentItem`` objects.

    Returns ``(items, warnings)``. Blocks that do not match the recognised
    grammar, or that lack an explicit answer/explanation, are skipped and
    reported as warnings rather than raising or fabricating data.
    """
    items: list[AssessmentItem] = []
    warnings: list[str] = []

    blocks = [b for b in _QUESTION_BLOCK_SPLIT.split(body) if b.strip()]
    next_code = start_index

    for block in blocks:
        if not _QUESTION_PREFIX.match(block):
            continue  # not a recognised question block (e.g. intro sentence)

        first_line = block.split("\n", 1)[0]
        question_text = _QUESTION_PREFIX.sub("", first_line, count=1).strip()

        options = [(m.group(1).upper(), m.group(2).strip()) for m in _OPTION_LINE.finditer(block)]
        answer_match = _ANSWER_LINE.search(block)
        explanation_match = _EXPLANATION_LINE.search(block)

        if answer_match is None:
            warnings.append(
                f"Skipped assessment item — no answer key found for question "
                f"'{question_text[:60]}'."
            )
            continue
        if explanation_match is None:
            warnings.append(
                f"Skipped assessment item — no explanation found for question "
                f"'{question_text[:60]}'."
            )
            continue

        answer_raw = answer_match.group(1).strip()
        explanation_text = explanation_match.group(1).strip()

        resolved_fields = _resolve_item_fields(options=options, answer_raw=answer_raw)
        if resolved_fields is None:
            warnings.append(
                f"Skipped assessment item — could not resolve the answer for "
                f"question '{question_text[:60]}'."
            )
            continue

        try:
            items.append(
                AssessmentItem(
                    code=f"Q-{next_code:03d}",
                    question=question_text,
                    item_type=resolved_fields.item_type,
                    difficulty=difficulty,
                    options=resolved_fields.options,
                    correct_answer=resolved_fields.correct_answer,
                    explanation=explanation_text,
                    marks=1,
                )
            )
        except ValidationError as exc:
            warnings.append(
                f"Skipped assessment item for question '{question_text[:60]}': {exc}"
            )
            continue

        next_code += 1

    return items, warnings


@dataclass(frozen=True)
class _ResolvedItemFields:
    """The item_type/options/correct_answer combination resolved from a Q/A block."""

    item_type: AssessmentItemType
    options: list[str]
    correct_answer: str


def _resolve_item_fields(
    options: list[tuple[str, str]],
    answer_raw: str,
) -> _ResolvedItemFields | None:
    """Determine item_type/options/correct_answer, or None if unresolvable."""
    if len(options) >= 2:
        letter_map = {letter: text for letter, text in options}
        resolved: str | None = None
        if len(answer_raw) == 1 and answer_raw.upper() in letter_map:
            resolved = letter_map[answer_raw.upper()]
        else:
            for _, text in options:
                if text.strip().lower() == answer_raw.strip().lower():
                    resolved = text
                    break
        if resolved is None:
            return None
        return _ResolvedItemFields(
            item_type=AssessmentItemType.MULTIPLE_CHOICE,
            options=[text for _, text in options],
            correct_answer=resolved,
        )

    if answer_raw.strip().lower() in ("true", "false"):
        return _ResolvedItemFields(
            item_type=AssessmentItemType.TRUE_FALSE,
            options=["True", "False"],
            correct_answer="True" if answer_raw.strip().lower() == "true" else "False",
        )

    word_count = len(answer_raw.split())
    item_type = (
        AssessmentItemType.SHORT_ANSWER
        if word_count <= _MAX_SHORT_ANSWER_WORDS
        else AssessmentItemType.LONG_ANSWER
    )
    return _ResolvedItemFields(
        item_type=item_type,
        options=[],
        correct_answer=answer_raw,
    )


# ══════════════════════════════════════════════════════════════════════════════
# Curriculum reference registry (see module docstring, exception 1)
# ══════════════════════════════════════════════════════════════════════════════

_CURRICULUM_REGISTRY: dict[EducationLevelHint, Curriculum] = {
    EducationLevelHint.NURSERY: Curriculum(
        code="UG-ECD-2019",
        name="Uganda Early Childhood Development Framework",
        authority="Uganda NCDC",
        year=2019,
    ),
    EducationLevelHint.PRIMARY: Curriculum(
        code="UG-PRI-2018",
        name="Uganda Primary School Curriculum",
        authority="Uganda NCDC",
        year=2018,
    ),
    EducationLevelHint.LOWER_SECONDARY: Curriculum(
        code="UG-LSEC-2020",
        name="Uganda Lower Secondary Competency-Based Curriculum",
        authority="Uganda NCDC",
        year=2020,
    ),
    EducationLevelHint.UPPER_SECONDARY: Curriculum(
        code="UG-USEC-2013",
        name="Uganda Advanced Level Curriculum",
        authority="Uganda NCDC",
        year=2013,
    ),
    EducationLevelHint.TERTIARY: Curriculum(
        code="UG-TERT-2020",
        name="Uganda Tertiary Education Curriculum Framework",
        authority="Uganda NCDC",
        year=2020,
    ),
    EducationLevelHint.VOCATIONAL: Curriculum(
        code="UG-TVET-2020",
        name="Uganda TVET Curriculum Framework",
        authority="Uganda Business and Technical Examinations Board",
        year=2020,
    ),
}

_SUBJECT_ABBREVIATIONS: dict[SubjectArea, str] = {
    SubjectArea.MATHEMATICS: "MTH",
    SubjectArea.ENGLISH: "ENG",
    SubjectArea.SCIENCE: "SCI",
    SubjectArea.SOCIAL_STUDIES: "SST",
    SubjectArea.ICT: "ICT",
    SubjectArea.KISWAHILI: "KIS",
    SubjectArea.RELIGIOUS_EDUCATION: "RE",
    SubjectArea.PHYSICAL_EDUCATION: "PE",
    SubjectArea.AGRICULTURE: "AGR",
    SubjectArea.ARTS_AND_CRAFTS: "ART",
    SubjectArea.MUSIC: "MUS",
    SubjectArea.HOME_ECONOMICS: "HEC",
    SubjectArea.COMMERCE: "COM",
    SubjectArea.HISTORY: "HIS",
    SubjectArea.GEOGRAPHY: "GEO",
    SubjectArea.BIOLOGY: "BIO",
    SubjectArea.CHEMISTRY: "CHE",
    SubjectArea.PHYSICS: "PHY",
    SubjectArea.OTHER: "OTH",
}

_CONTENT_TYPE_MAP: dict[SectionType, ContentType] = {
    SectionType.EXAMPLES: ContentType.EXAMPLE,
    SectionType.EXERCISES: ContentType.PROCEDURE,
    SectionType.ACTIVITIES: ContentType.PROCEDURE,
    SectionType.SUMMARY: ContentType.SUMMARY,
    SectionType.INTRODUCTION: ContentType.CONCEPT,
    SectionType.OBJECTIVES: ContentType.CONCEPT,
    SectionType.CONTENT: ContentType.CONCEPT,
    SectionType.TOPIC: ContentType.CONCEPT,
    SectionType.SUB_TOPIC: ContentType.CONCEPT,
    SectionType.UNKNOWN: ContentType.CONCEPT,
}

_EXCLUDED_CONTENT_SECTION_TYPES = frozenset(
    {SectionType.LEARNING_OUTCOMES, SectionType.ASSESSMENT, SectionType.REFERENCES}
)


# ══════════════════════════════════════════════════════════════════════════════
# CKOFieldMapper
# ══════════════════════════════════════════════════════════════════════════════


class CKOFieldMapper:
    """
    Stateless, deterministic mapper from pipeline output to CKO schema fields.

    Injected into ``CKOGenerator`` so the mapping strategy can be swapped or
    subclassed independently of generation orchestration and validation.
    """

    # ── Topic splitting ──────────────────────────────────────────────────

    def split_into_topic_blocks(self, document: IntermediateDocument) -> list[TopicBlock]:
        """Delegates to the module-level :func:`split_into_topic_blocks`."""
        return split_into_topic_blocks(document)

    # ── Curriculum placement ──────────────────────────────────────────────

    def map_curriculum(self, document: IntermediateDocument) -> Curriculum:
        curriculum = _CURRICULUM_REGISTRY.get(document.education_level)
        if curriculum is None:
            raise ValueError(
                f"No curriculum reference is registered for education level "
                f"'{document.education_level}'."
            )
        return curriculum

    def map_education_level_info(self, document: IntermediateDocument) -> EducationLevelInfo:
        return EducationLevelInfo(
            level=EducationLevel(document.education_level.value),
            grade_or_year=self._grade_or_year(document),
        )

    def map_subject(
        self,
        document: IntermediateDocument,
        education_level_info: EducationLevelInfo,
        topic: Topic,
    ) -> Subject:
        subject_area = SubjectArea(document.subject.value)
        abbreviation = _SUBJECT_ABBREVIATIONS.get(subject_area, subject_area.value[:3].upper())
        grade = education_level_info.grade_or_year
        label = subject_area.value.replace("_", " ").title()

        return Subject(
            code=f"{abbreviation}-{grade}",
            name=f"{label} — {grade}",
            subject_area=subject_area,
            education_level=education_level_info,
            description=f"{label} curriculum content for {grade}.",
            topics=[topic],
        )

    # ── Topic ──────────────────────────────────────────────────────────────

    def map_topic(self, block: TopicBlock) -> tuple[Topic, list[str]]:
        warnings: list[str] = []
        title = block.title[:200] or "Untitled Topic"
        code = f"T-{block.index + 1:03d}"

        description = ""
        if block.heading_section is not None:
            description = block.heading_section.body.strip()
        if not description:
            description = f"Curriculum topic covering {title}."
            warnings.append(
                f"Topic '{title}' has no descriptive body in the source "
                "document; using a templated description."
            )
        description = description[:2000]

        outcome_lines: list[str] = []
        for section in block.all_sections:
            if section.section_type == SectionType.LEARNING_OUTCOMES:
                outcome_lines.extend(split_outcome_lines(section.body))

        learning_outcomes = [
            LearningOutcome(
                code=f"LO-{i:03d}",
                statement=line,
                bloom_level=infer_bloom_level(line),
            )
            for i, line in enumerate(outcome_lines, start=1)
        ]
        if not learning_outcomes:
            warnings.append(f"Topic '{title}' has no extractable learning outcomes.")

        difficulty = _highest_bloom_level([lo.bloom_level for lo in learning_outcomes])

        topic = Topic(
            code=code,
            name=title,
            description=description,
            difficulty=difficulty,
            learning_outcomes=learning_outcomes,
        )
        return topic, warnings

    # ── Knowledge content ────────────────────────────────────────────────

    def map_knowledge_content(
        self, block: TopicBlock
    ) -> tuple[list[KnowledgeContent], list[str]]:
        warnings: list[str] = []
        contents: list[KnowledgeContent] = []

        if block.heading_section is not None and block.heading_section.body.strip():
            contents.append(
                KnowledgeContent(
                    content_type=ContentType.CONCEPT,
                    title=(block.title[:300] or "Overview"),
                    body=block.heading_section.body.strip(),
                )
            )

        for section in block.member_sections:
            if section.section_type in _EXCLUDED_CONTENT_SECTION_TYPES:
                continue
            body = section.body.strip()
            if not body:
                continue

            content_type = _CONTENT_TYPE_MAP.get(section.section_type, ContentType.CONCEPT)
            title = (section.heading or content_type.value.replace("_", " ").title())[:300]
            try:
                contents.append(
                    KnowledgeContent(content_type=content_type, title=title, body=body)
                )
            except ValidationError as exc:
                warnings.append(f"Skipped section '{title}': {exc}")

        return contents, warnings

    # ── Assessment ───────────────────────────────────────────────────────

    def map_assessment_items(
        self, block: TopicBlock, topic: Topic
    ) -> tuple[list[AssessmentItem], list[str]]:
        items: list[AssessmentItem] = []
        warnings: list[str] = []
        next_index = 1

        for section in block.all_sections:
            if section.section_type != SectionType.ASSESSMENT:
                continue
            parsed_items, parse_warnings = extract_assessment_items(
                section.body, difficulty=topic.difficulty, start_index=next_index
            )
            items.extend(parsed_items)
            warnings.extend(parse_warnings)
            next_index += len(parsed_items)

        return items, warnings

    # ── Competencies (see module docstring, exception 2) ───────────────────

    def derive_competencies(self, topic: Topic, subject_code: str) -> list[Competency]:
        if topic.learning_outcomes:
            description = (
                "Demonstrate the knowledge and skills described in the "
                f"learning outcomes for {topic.name}."
            )
        else:
            description = f"Demonstrate foundational understanding of {topic.name}."

        return [
            Competency(
                code=f"{subject_code}-C1",
                description=description[:500],
                competency_type=CompetencyType.KNOWLEDGE,
                bloom_level=topic.difficulty,
            )
        ]

    # ── Metadata / traceability ─────────────────────────────────────────────

    def map_metadata(
        self,
        document: IntermediateDocument,
        block: TopicBlock,
        generator_version: str,
    ) -> CKOMetadata:
        line_numbers = [
            n
            for section in block.all_sections
            for n in (section.start_line, section.end_line)
        ]
        source_page = f"lines {min(line_numbers)}-{max(line_numbers)}" if line_numbers else None

        tags = [document.subject.value, document.education_level.value]
        if document.class_level != ClassLevel.UNKNOWN:
            tags.append(document.class_level.value)
        if document.document_type != DocumentType.UNKNOWN:
            tags.append(document.document_type.value)

        return CKOMetadata(
            created_by=f"cko-generator/{generator_version}",
            source=document.source.source_path,
            source_page=source_page,
            tags=tags,
            extra={
                "document_title": document.title,
                "generator_version": generator_version,
                "pipeline_version": document.pipeline_version,
                "topic_block_index": block.index,
            },
        )

    # ── Internal helpers ─────────────────────────────────────────────────

    @staticmethod
    def _grade_or_year(document: IntermediateDocument) -> str:
        if document.class_level != ClassLevel.UNKNOWN:
            return document.class_level.value.upper()
        return document.education_level.value.replace("_", " ").title()
