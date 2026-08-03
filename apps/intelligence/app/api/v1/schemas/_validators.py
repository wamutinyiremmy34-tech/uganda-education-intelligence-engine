"""
Reusable Pydantic v2 annotated validators for API-facing schemas.

``NormalisedStr`` is a ``BeforeValidator`` that lowercases any string
value before Pydantic's own type/enum coercion runs.  Wrapping an enum
field with it makes the field accept any casing the client chooses —
``"SCIENCE"``, ``"Science"``, ``"science"`` all parse correctly to
``SubjectArea.SCIENCE``.

Usage::

    from typing import Annotated
    from pydantic import BeforeValidator
    from app.api.v1.schemas._validators import normalise_str_enum

    class MyRequest(BaseModel):
        subject_area: Annotated[SubjectArea | None, BeforeValidator(normalise_str_enum)] = None

The validator is intentionally narrow: it only lowercases plain ``str``
values and passes everything else through unchanged, so ``None`` and
already-coerced enum instances are never accidentally stringified.
"""

from __future__ import annotations

from typing import Any


def normalise_str_enum(value: Any) -> Any:
    """
    Lowercase a string value before enum coercion.

    Passes non-string values through unchanged so ``None`` and pre-coerced
    enum members are never affected.
    """
    if isinstance(value, str):
        return value.strip().lower()
    return value
