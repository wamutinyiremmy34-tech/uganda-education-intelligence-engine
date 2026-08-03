"""
Uganda curriculum CKO fixtures for RAG validation tests.

Six subjects from the Uganda NCDC curriculum, one CKO each:
  - Mathematics  (P5, Primary)
  - Biology      (S2, Lower Secondary)
  - Chemistry    (S3, Lower Secondary)
  - Physics      (S2, Lower Secondary)
  - English      (P6, Primary)
  - Geography    (S1, Lower Secondary)

Every CKO is a *real*, educationally accurate knowledge object written to the
Uganda NCDC syllabus — not lorem-ipsum filler — so the retrieval and evaluator
tests reflect the real content the pipeline will handle in production.

These are module-level factory functions (not pytest fixtures) so the RAG
integration conftest can call them directly when seeding the vector store.
"""

from __future__ import annotations

from app.knowledge.schemas.cko import CanonicalKnowledgeObject
from app.knowledge.schemas.content import KnowledgeContent
from app.knowledge.schemas.curriculum import (
    Competency,
    Curriculum,
    EducationLevelInfo,
    LearningOutcome,
    Subject,
    Topic,
)
from app.knowledge.schemas.enums import (
    CompetencyType,
    ContentType,
    DifficultyLevel,
    EducationLevel,
    SubjectArea,
)
from app.knowledge.schemas.metadata import CKOMetadata

# ── Shared curriculum descriptor ───────────────────────────────────────────────

def _ug_primary() -> Curriculum:
    return Curriculum(
        code="UG-PRI-2018",
        name="Uganda Primary School Curriculum 2018",
        authority="Uganda NCDC",
        year=2018,
    )

def _ug_secondary() -> Curriculum:
    return Curriculum(
        code="UG-SEC-2018",
        name="Uganda Secondary School Curriculum 2018",
        authority="Uganda NCDC",
        year=2018,
    )


# ── Mathematics — P5, Primary ──────────────────────────────────────────────────

def make_mathematics_cko() -> CanonicalKnowledgeObject:
    """P5 Mathematics: Fractions — concepts and operations."""
    lo = LearningOutcome(
        code="LO-001",
        statement="Add and subtract fractions with different denominators.",
        bloom_level=DifficultyLevel.APPLY,
    )
    topic = Topic(
        code="T-FRAC",
        name="Fractions",
        description="Understanding, comparing, and performing operations on fractions.",
        learning_outcomes=[lo],
    )
    edu = EducationLevelInfo(level=EducationLevel.PRIMARY, grade_or_year="P5")
    subject = Subject(
        code="MTH-P5",
        name="Mathematics — Primary Five",
        subject_area=SubjectArea.MATHEMATICS,
        education_level=edu,
        description="P5 Mathematics: numbers, fractions, geometry, and measurement.",
        topics=[topic],
    )
    competency = Competency(
        code="MTH-P5-C1",
        description="Apply arithmetic operations to solve fraction problems.",
        competency_type=CompetencyType.SKILL,
        bloom_level=DifficultyLevel.APPLY,
    )
    content = KnowledgeContent(
        content_type=ContentType.CONCEPT,
        title="Adding and Subtracting Fractions",
        body=(
            "A fraction represents a part of a whole. The top number is the numerator "
            "and the bottom number is the denominator.\n\n"
            "To add or subtract fractions with different denominators:\n"
            "1. Find the Lowest Common Denominator (LCD) of both fractions.\n"
            "2. Convert each fraction to an equivalent fraction with the LCD.\n"
            "3. Add or subtract the numerators; keep the denominator the same.\n"
            "4. Simplify the result if possible.\n\n"
            "Example: 1/3 + 1/4\n"
            "LCD of 3 and 4 = 12\n"
            "1/3 = 4/12,  1/4 = 3/12\n"
            "4/12 + 3/12 = 7/12"
        ),
        worked_examples=[
            "Calculate 2/5 + 1/3.\n"
            "LCD = 15.  2/5 = 6/15,  1/3 = 5/15.  6/15 + 5/15 = 11/15.",
            "Calculate 3/4 − 1/6.\n"
            "LCD = 12.  3/4 = 9/12,  1/6 = 2/12.  9/12 − 2/12 = 7/12.",
        ],
        key_terms=["fraction", "numerator", "denominator",
                   "lowest common denominator", "equivalent fraction"],
    )
    return CanonicalKnowledgeObject(
        metadata=CKOMetadata(
            id="cko-mth-p5-fractions",
            source="Uganda Primary Mathematics Textbook, P5",
        ),
        curriculum=_ug_primary(),
        subject=subject,
        topic=topic,
        competencies=[competency],
        knowledge_content=[content],
        overall_difficulty=DifficultyLevel.APPLY,
    )


# ── Biology — S2, Lower Secondary ─────────────────────────────────────────────

def make_biology_cko() -> CanonicalKnowledgeObject:
    """S2 Biology: Photosynthesis."""
    lo = LearningOutcome(
        code="LO-001",
        statement="Explain the process of photosynthesis in green plants.",
        bloom_level=DifficultyLevel.UNDERSTAND,
    )
    topic = Topic(
        code="T-PHOTO",
        name="Photosynthesis",
        description="How green plants manufacture food using light energy, water, and CO₂.",
        learning_outcomes=[lo],
    )
    edu = EducationLevelInfo(level=EducationLevel.LOWER_SECONDARY, grade_or_year="S2")
    subject = Subject(
        code="BIO-S2",
        name="Biology — Senior Two",
        subject_area=SubjectArea.BIOLOGY,
        education_level=edu,
        description="O-Level Biology: nutrition, respiration, reproduction, and ecology.",
        topics=[topic],
    )
    competency = Competency(
        code="BIO-S2-C1",
        description="Understand photosynthesis as the basis of energy in ecosystems.",
        competency_type=CompetencyType.KNOWLEDGE,
        bloom_level=DifficultyLevel.UNDERSTAND,
    )
    content = KnowledgeContent(
        content_type=ContentType.CONCEPT,
        title="Photosynthesis in Green Plants",
        body=(
            "Photosynthesis is the process by which green plants use light energy to "
            "convert carbon dioxide (CO₂) and water (H₂O) into glucose and oxygen.\n\n"
            "Overall equation:\n"
            "  6CO₂ + 6H₂O  →(light energy, chlorophyll)→  C₆H₁₂O₆ + 6O₂\n\n"
            "The chlorophyll pigment in chloroplasts absorbs sunlight. Two stages occur:\n"
            "1. Light-dependent reactions (thylakoid membrane): light splits water, "
            "   releasing oxygen and producing ATP and NADPH.\n"
            "2. Light-independent reactions / Calvin cycle (stroma): ATP and NADPH are "
            "   used to fix CO₂ into glucose.\n\n"
            "Factors affecting the rate of photosynthesis: light intensity, CO₂ "
            "concentration, temperature, and water availability."
        ),
        worked_examples=[
            "A leaf is placed in dilute sodium hydrogen carbonate solution and "
            "illuminated. Oxygen bubbles appear on the leaf surface — evidence that "
            "photosynthesis is occurring and oxygen is being released."
        ],
        key_terms=["photosynthesis", "chlorophyll", "chloroplast", "glucose",
                   "carbon dioxide", "oxygen", "Calvin cycle", "ATP", "NADPH",
                   "thylakoid", "stroma", "light-dependent"],
    )
    return CanonicalKnowledgeObject(
        metadata=CKOMetadata(
            id="cko-bio-s2-photosynthesis",
            source="Uganda O-Level Biology Textbook, S2",
        ),
        curriculum=_ug_secondary(),
        subject=subject,
        topic=topic,
        competencies=[competency],
        knowledge_content=[content],
        overall_difficulty=DifficultyLevel.UNDERSTAND,
    )


# ── Chemistry — S3, Lower Secondary ───────────────────────────────────────────

def make_chemistry_cko() -> CanonicalKnowledgeObject:
    """S3 Chemistry: Chemical bonding — ionic and covalent bonds."""
    lo = LearningOutcome(
        code="LO-001",
        statement="Distinguish between ionic and covalent bonding with examples.",
        bloom_level=DifficultyLevel.ANALYSE,
    )
    topic = Topic(
        code="T-BOND",
        name="Chemical Bonding",
        description="Ionic bonds, covalent bonds, and the properties they produce.",
        learning_outcomes=[lo],
    )
    edu = EducationLevelInfo(level=EducationLevel.LOWER_SECONDARY, grade_or_year="S3")
    subject = Subject(
        code="CHEM-S3",
        name="Chemistry — Senior Three",
        subject_area=SubjectArea.CHEMISTRY,
        education_level=edu,
        description="O-Level Chemistry: atomic structure, bonding, reactions, and organic chemistry.",
        topics=[topic],
    )
    competency = Competency(
        code="CHEM-S3-C1",
        description="Analyse the type of bonding in a compound from its properties.",
        competency_type=CompetencyType.SKILL,
        bloom_level=DifficultyLevel.ANALYSE,
    )
    content = KnowledgeContent(
        content_type=ContentType.CONCEPT,
        title="Ionic and Covalent Bonding",
        body=(
            "A chemical bond is the force holding atoms together in a compound.\n\n"
            "**Ionic bonds** form between a metal and a non-metal. The metal loses "
            "electrons to form a positive ion (cation) and the non-metal gains them "
            "to form a negative ion (anion). Electrostatic attraction holds the ions "
            "together in a lattice structure.\n"
            "Example: NaCl — sodium loses 1e⁻ (Na⁺), chlorine gains 1e⁻ (Cl⁻).\n\n"
            "Properties of ionic compounds: high melting points, soluble in water, "
            "conduct electricity when molten or dissolved.\n\n"
            "**Covalent bonds** form between two non-metals that share electron pairs. "
            "Each shared pair forms one bond.\n"
            "Example: H₂O — oxygen shares 2 pairs with two hydrogen atoms.\n\n"
            "Properties of covalent compounds: usually low melting points, often "
            "insoluble in water, poor conductors of electricity."
        ),
        worked_examples=[
            "Explain why NaCl conducts electricity when dissolved in water but not "
            "when solid.\nAnswer: In solution the Na⁺ and Cl⁻ ions are free to move "
            "and carry charge. In the solid lattice the ions are fixed in position."
        ],
        key_terms=["ionic bond", "covalent bond", "electron", "cation", "anion",
                   "lattice", "electrostatic", "NaCl", "H₂O", "shared pair"],
    )
    return CanonicalKnowledgeObject(
        metadata=CKOMetadata(
            id="cko-chem-s3-bonding",
            source="Uganda O-Level Chemistry Textbook, S3",
        ),
        curriculum=_ug_secondary(),
        subject=subject,
        topic=topic,
        competencies=[competency],
        knowledge_content=[content],
        overall_difficulty=DifficultyLevel.ANALYSE,
    )


# ── Physics — S2, Lower Secondary ─────────────────────────────────────────────

def make_physics_cko() -> CanonicalKnowledgeObject:
    """S2 Physics: Newton's laws of motion."""
    lo = LearningOutcome(
        code="LO-001",
        statement="State and apply Newton's three laws of motion to everyday situations.",
        bloom_level=DifficultyLevel.APPLY,
    )
    topic = Topic(
        code="T-NEWTON",
        name="Newton's Laws of Motion",
        description="The three laws that govern the relationship between force and motion.",
        learning_outcomes=[lo],
    )
    edu = EducationLevelInfo(level=EducationLevel.LOWER_SECONDARY, grade_or_year="S2")
    subject = Subject(
        code="PHY-S2",
        name="Physics — Senior Two",
        subject_area=SubjectArea.PHYSICS,
        education_level=edu,
        description="O-Level Physics: mechanics, heat, light, and electricity.",
        topics=[topic],
    )
    competency = Competency(
        code="PHY-S2-C1",
        description="Apply Newton's laws to explain and predict the motion of objects.",
        competency_type=CompetencyType.SKILL,
        bloom_level=DifficultyLevel.APPLY,
    )
    content = KnowledgeContent(
        content_type=ContentType.PRINCIPLE,
        title="Newton's Three Laws of Motion",
        body=(
            "**Newton's First Law (Law of Inertia):**\n"
            "An object at rest stays at rest, and an object in motion stays in motion "
            "at constant velocity, unless acted upon by an unbalanced external force.\n"
            "Example: A book on a table does not move until a force pushes it.\n\n"
            "**Newton's Second Law (F = ma):**\n"
            "The acceleration of an object is directly proportional to the net force "
            "acting on it and inversely proportional to its mass.\n"
            "Formula: F = m × a, where F is force in Newtons, m is mass in kg, "
            "and a is acceleration in m/s².\n\n"
            "**Newton's Third Law (Action–Reaction):**\n"
            "For every action there is an equal and opposite reaction.\n"
            "Example: When a gun fires a bullet forward, the gun recoils backward."
        ),
        worked_examples=[
            "A 5 kg object is pushed with a net force of 20 N. Find its acceleration.\n"
            "F = ma → a = F/m = 20/5 = 4 m/s²."
        ],
        key_terms=["Newton's laws", "inertia", "force", "mass", "acceleration",
                   "F = ma", "action", "reaction", "net force"],
    )
    return CanonicalKnowledgeObject(
        metadata=CKOMetadata(
            id="cko-phy-s2-newton",
            source="Uganda O-Level Physics Textbook, S2",
        ),
        curriculum=_ug_secondary(),
        subject=subject,
        topic=topic,
        competencies=[competency],
        knowledge_content=[content],
        overall_difficulty=DifficultyLevel.APPLY,
    )


# ── English — P6, Primary ──────────────────────────────────────────────────────

def make_english_cko() -> CanonicalKnowledgeObject:
    """P6 English: Comprehension skills and reading strategies."""
    lo = LearningOutcome(
        code="LO-001",
        statement="Identify the main idea, supporting details, and author's purpose in a text.",
        bloom_level=DifficultyLevel.ANALYSE,
    )
    topic = Topic(
        code="T-COMP",
        name="Reading Comprehension",
        description="Strategies for understanding and analysing written texts.",
        learning_outcomes=[lo],
    )
    edu = EducationLevelInfo(level=EducationLevel.PRIMARY, grade_or_year="P6")
    subject = Subject(
        code="ENG-P6",
        name="English — Primary Six",
        subject_area=SubjectArea.ENGLISH,
        education_level=edu,
        description="P6 English: reading, writing, grammar, and oral communication.",
        topics=[topic],
    )
    competency = Competency(
        code="ENG-P6-C1",
        description="Read and interpret written texts at P6 level with comprehension.",
        competency_type=CompetencyType.SKILL,
        bloom_level=DifficultyLevel.ANALYSE,
    )
    content = KnowledgeContent(
        content_type=ContentType.PROCEDURE,
        title="Reading Comprehension Strategies",
        body=(
            "Reading comprehension means understanding what a text says, what it means, "
            "and why the author wrote it.\n\n"
            "Key strategies:\n"
            "1. **Skim** first — read the title, headings, and first sentences to get "
            "   a general idea.\n"
            "2. **Identify the main idea** — what is the central point of the passage?\n"
            "3. **Find supporting details** — sentences or facts that back up the main idea.\n"
            "4. **Infer meaning** — use context clues when a word is unfamiliar.\n"
            "5. **Identify the author's purpose** — to inform, persuade, or entertain.\n\n"
            "When answering comprehension questions:\n"
            "- Re-read the relevant paragraph carefully.\n"
            "- Answer in complete sentences.\n"
            "- Use evidence from the text to support your answer."
        ),
        worked_examples=[
            "Read: 'Malaria is caused by a parasite transmitted by female Anopheles "
            "mosquitoes. It is one of the leading causes of death in Uganda.'\n"
            "Main idea: Malaria is a serious disease in Uganda.\n"
            "Supporting detail: It is transmitted by Anopheles mosquitoes."
        ],
        key_terms=["comprehension", "main idea", "supporting detail", "inference",
                   "author's purpose", "context clue", "skim"],
    )
    return CanonicalKnowledgeObject(
        metadata=CKOMetadata(
            id="cko-eng-p6-comprehension",
            source="Uganda Primary English Textbook, P6",
        ),
        curriculum=_ug_primary(),
        subject=subject,
        topic=topic,
        competencies=[competency],
        knowledge_content=[content],
        overall_difficulty=DifficultyLevel.ANALYSE,
    )


# ── Geography — S1, Lower Secondary ───────────────────────────────────────────

def make_geography_cko() -> CanonicalKnowledgeObject:
    """S1 Geography: The water cycle (hydrological cycle)."""
    lo = LearningOutcome(
        code="LO-001",
        statement="Describe the stages of the water cycle and their importance.",
        bloom_level=DifficultyLevel.UNDERSTAND,
    )
    topic = Topic(
        code="T-WATER",
        name="The Water Cycle",
        description="The continuous movement of water through the environment.",
        learning_outcomes=[lo],
    )
    edu = EducationLevelInfo(level=EducationLevel.LOWER_SECONDARY, grade_or_year="S1")
    subject = Subject(
        code="GEO-S1",
        name="Geography — Senior One",
        subject_area=SubjectArea.GEOGRAPHY,
        education_level=edu,
        description="O-Level Geography: map reading, climate, water, and population.",
        topics=[topic],
    )
    competency = Competency(
        code="GEO-S1-C1",
        description="Explain hydrological processes and their effect on the environment.",
        competency_type=CompetencyType.KNOWLEDGE,
        bloom_level=DifficultyLevel.UNDERSTAND,
    )
    content = KnowledgeContent(
        content_type=ContentType.CONCEPT,
        title="The Water Cycle (Hydrological Cycle)",
        body=(
            "The water cycle is the continuous movement of water between the Earth's "
            "surface and the atmosphere.\n\n"
            "Main stages:\n"
            "1. **Evaporation** — heat from the sun causes water in oceans, lakes, and "
            "   rivers to change from liquid to water vapour and rise into the atmosphere.\n"
            "2. **Transpiration** — plants release water vapour through their leaves "
            "   (combined with evaporation = evapotranspiration).\n"
            "3. **Condensation** — water vapour cools at altitude and condenses to form "
            "   clouds and fog.\n"
            "4. **Precipitation** — water falls from clouds as rain, hail, or snow.\n"
            "5. **Surface run-off and infiltration** — water flows over land into rivers "
            "   or seeps into the ground to replenish groundwater.\n\n"
            "Importance: The water cycle ensures freshwater is continuously recycled and "
            "distributed across the Earth, supporting life, agriculture, and ecosystems."
        ),
        worked_examples=[
            "On a hot day in Uganda, Lake Victoria loses millions of litres to evaporation. "
            "This water vapour rises, cools over the highlands, condenses into clouds, and "
            "falls as rain over western Uganda — completing part of the water cycle."
        ],
        key_terms=["water cycle", "hydrological cycle", "evaporation", "transpiration",
                   "condensation", "precipitation", "run-off", "infiltration",
                   "groundwater", "evapotranspiration"],
    )
    return CanonicalKnowledgeObject(
        metadata=CKOMetadata(
            id="cko-geo-s1-water-cycle",
            source="Uganda O-Level Geography Textbook, S1",
        ),
        curriculum=_ug_secondary(),
        subject=subject,
        topic=topic,
        competencies=[competency],
        knowledge_content=[content],
        overall_difficulty=DifficultyLevel.UNDERSTAND,
    )


# ── Convenience: all six ────────────────────────────────────────────────────────

ALL_SUBJECT_CKOS: list[tuple[str, object]] = [
    ("mathematics", make_mathematics_cko),
    ("biology",     make_biology_cko),
    ("chemistry",   make_chemistry_cko),
    ("physics",     make_physics_cko),
    ("english",     make_english_cko),
    ("geography",   make_geography_cko),
]
