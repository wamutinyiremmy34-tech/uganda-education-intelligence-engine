"""
TutorResponseParser — parses the LLM's raw text into structured tutor
response fields.

Deterministic parsing only: attempts to interpret the LLM's response as
the JSON object ``TUTOR_SYSTEM_PROMPT`` (see ``prompts/templates.py``)
asks for. If the model — or a placeholder/test double, like the current
``GemmaProvider`` — returns anything else, this degrades gracefully:
the whole raw response becomes the answer, with empty structured fields,
rather than raising. A malformed LLM response should never break the
skill.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ParsedTutorResponse:
    answer: str
    key_points: list[str] = field(default_factory=list)
    examples: list[str] = field(default_factory=list)
    practice_questions: list[str] = field(default_factory=list)
    learning_outcomes: list[str] = field(default_factory=list)
    # True if the LLM's response was successfully parsed as the expected JSON shape.
    is_structured: bool = False


class TutorResponseParser:
    def parse(self, raw_text: str) -> ParsedTutorResponse:
        data = self._try_load_json(raw_text)
        if not isinstance(data, dict):
            return ParsedTutorResponse(answer=raw_text.strip())

        answer = data.get("answer")
        if not isinstance(answer, str) or not answer.strip():
            return ParsedTutorResponse(answer=raw_text.strip())

        return ParsedTutorResponse(
            answer=answer.strip(),
            key_points=_string_list(data.get("key_points")),
            examples=_string_list(data.get("examples")),
            practice_questions=_string_list(data.get("practice_questions")),
            learning_outcomes=_string_list(data.get("learning_outcomes")),
            is_structured=True,
        )

    @staticmethod
    def _try_load_json(raw_text: str) -> object:
        try:
            return json.loads(raw_text)
        except json.JSONDecodeError:
            return None


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]
