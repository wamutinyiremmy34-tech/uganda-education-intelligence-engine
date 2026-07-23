"""
Tutor Skill prompt template content.

This is the one place actual prompt wording lives for this skill.
``TutorPromptBuilder`` (see ``builder.py``) composes these fixed section
templates with per-request data (curriculum metadata, retrieved CKOs, the
student's question) — nothing here is request-specific, and nothing
outside this module inlines prompt wording of its own. That is what "do
not hardcode prompts" means in practice for a skill that must actually
call an LLM: the wording lives in one named, swappable resource behind an
injectable ``BaseTutorPromptBuilder``, not scattered ad hoc through
``TutorService``'s business logic.

The system prompt asks the model to reply with a single JSON object so
``TutorResponseParser`` can deterministically split the reply into
answer / key_points / examples / practice_questions / learning_outcomes.
"""

from __future__ import annotations

TUTOR_SYSTEM_PROMPT = """You are a patient, encouraging tutor for Ugandan learners, teaching strictly within the Uganda NCDC curriculum.

Rules:
- Ground every explanation in the curriculum content provided below — never state a fact that isn't supported by it.
- Write for the learner's grade/level using clear, simple language.
- Respond with ONLY a single JSON object, no other text, in exactly this shape:

{
  "answer": "the full explanation, in plain language",
  "key_points": ["short bullet point", "..."],
  "examples": ["a worked example or illustration", "..."],
  "practice_questions": ["a question the learner could try next", "..."],
  "learning_outcomes": ["which learning outcome(s) this explanation addresses", "..."]
}"""

CURRICULUM_CONTEXT_HEADER = "## Curriculum Context"
RETRIEVED_KNOWLEDGE_HEADER = "## Retrieved Knowledge"
CONVERSATION_HISTORY_HEADER = "## Conversation History"
STUDENT_QUESTION_HEADER = "## Student Question"
NO_RETRIEVED_KNOWLEDGE_NOTE = (
    "(No curriculum content was retrieved for this question — answer only if you can do so "
    "safely within the rules above; otherwise say this topic isn't covered yet.)"
)
