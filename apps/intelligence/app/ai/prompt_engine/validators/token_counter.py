"""
count_tokens — approximate token counting for a rendered prompt.

No tokenizer library is added as a new dependency for this: Gemma Cloud
doesn't expose one in this project's dependency set, so this uses the
common, widely-documented approximation of ~4 characters per token
(the same rule of thumb OpenAI and Google both publish for rough
estimation) rather than an exact BPE count. Good enough to size a prompt
against a token budget; not a substitute for a provider's own exact usage
reporting (see ``GenerateResponse.prompt_tokens``/``completion_tokens``
for the real count, once a live call has actually been made).
"""

from __future__ import annotations

_CHARS_PER_TOKEN_APPROXIMATION = 4


def count_tokens(text: str) -> int:
    """Approximate the token count of *text* — 0 for empty text, otherwise at least 1."""
    if not text:
        return 0
    return max(1, len(text) // _CHARS_PER_TOKEN_APPROXIMATION)
