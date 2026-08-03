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

Robustness against real-world LLM output variations
----------------------------------------------------
Qwen3 (and some other instruction-tuned models) can prepend a chain-of-
thought block before the JSON output:

    <think>
    Let me reason through this…
    </think>

    {"answer": "…", …}

They may also wrap the JSON in a Markdown code fence:

    ```json
    {"answer": "…"}
    ```

``_extract_json_candidate`` handles both forms before ``json.loads`` is
attempted, so the parser is robust to either output style without
requiring callers to pre-sanitise the text.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

# Matches a Markdown code fence: ```json\n…\n``` or ```\n…\n```
_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*\n(.*?)\n```", re.DOTALL)

# Matches a Qwen3-style <think>…</think> block (including multi-line).
_THINK_TAG_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)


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
        candidate = _extract_json_candidate(raw_text)
        data = _try_load_json(candidate)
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


def _extract_json_candidate(raw_text: str) -> str:
    """
    Return the most likely JSON substring from *raw_text*.

    Extraction steps (tried in order, first success wins):
    1. Strip ``<think>…</think>`` blocks — Qwen3 chain-of-thought preamble.
    2. Extract content from a Markdown code fence (``` or ```json).
    3. Locate the first ``{`` and last ``}`` and return that slice — covers
       any remaining preamble/postamble around a bare JSON object.
    4. Fall back to the original text so the caller can attempt parsing
       and gracefully degrade.
    """
    # Step 1 — strip <think> blocks
    text = _THINK_TAG_RE.sub("", raw_text).strip()

    # Step 2 — extract from code fence
    fence_match = _CODE_FENCE_RE.search(text)
    if fence_match:
        return fence_match.group(1).strip()

    # Step 3 — extract bare JSON object by brace boundaries
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]

    # Step 4 — nothing found, return as-is
    return text


def _try_load_json(text: str) -> object:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]
